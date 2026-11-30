"""Traffic policy independent of inference and motor ownership. Times are monotonic."""
import threading


class TrafficPolicy:
    # Sign numbers directly select model-car PWM.
    # These are NOT km/h or a calibrated road-speed controller.
    SPEED_PWM = (10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 130)
    MIN_PWM = 40      # below about 40 PWM the car stalls: 10/20/30 signs mean "crawl" at 40
    BUMP_PWM = 50     # speed hump: same as the original car code ("f 50")
    BUMP_HOLD_S = 3.  # keep the bump speed this long after the sign leaves the view

    def __init__(self):
        self.lock = threading.RLock()
        self.at = None
        self.error = ''
        self.streak = {}
        self.red = False
        self.yellow = False
        self.limit = None
        self.stop_until = 0.
        self.stop_armed = True
        self.stop_last_seen = None
        self.labels = []
        self.bump_until = 0.
        self.parked = False
        # Station messages (verified by the AES-GCM tag only). Ignored after STATION_FRESH_S.
        self.station_at = None
        self.station_light = 0      # 0 none, 1 red, 2 yellow, 3 green
        self.station_stop = False   # red or yellow latched until the station sends green
        self.station_warning = 0    # 0 none, 1 road works, 2 accident, 3 obstacle, 4 slippery
        self.station_zone = 0       # zone speed limit in PWM, 0 = none

    STATION_FRESH_S = 10.

    def observe_station(self, value, at):
        """Apply one verified station status message (dict from v2x.protocol STATION)."""
        with self.lock:
            self.station_at = at
            self.station_light = value.get('traffic_light', 0)
            if self.station_light in (1, 2):
                self.station_stop = True
            elif self.station_light == 3:
                self.station_stop = False
            self.station_warning = value.get('road_warning', 0)
            self.station_zone = value.get('zone_speed_pwm', 0)

    def fresh_start(self):
        """Automatic started again: forget signs from earlier runs (speed, parked, bump, STOP wait,
        lights). A sign still in view is confirmed again within two frames; station messages are
        live and unaffected."""
        with self.lock:
            self.limit = None; self.parked = False; self.bump_until = 0.
            self.stop_until = 0.; self.stop_armed = True; self.stop_last_seen = None
            self.red = False; self.yellow = False; self.streak = {}

    def station_rules(self, now):
        """(stop reason or '', speed factor, zone cap or None) from a fresh station message."""
        if self.station_at is None or now-self.station_at > self.STATION_FRESH_S:
            self.station_stop = False   # stale: fall back to the car's own camera rules
            return '', 1., None
        if self.station_stop:
            return 'Station: %s light, waiting for green' % ('red' if self.station_light != 2 else 'yellow'), 1., None
        if self.station_warning == 2:
            return 'Station: accident ahead', 1., None
        if self.station_warning == 3:
            return 'Station: obstacle on road', 1., None
        factor = .5 if self.station_warning in (1, 4) else 1.
        return '', factor, (self.station_zone or None)

    def observe(self, labels, at, error=''):
        with self.lock:
            self.at, self.error = at, error
            labels = set(labels)
            self.labels = sorted(labels)
            self.streak = {label: self.streak.get(label, 0) + 1 for label in labels}
            confirmed = {label for label, count in self.streak.items() if count >= 2}
            if 'stop_sign' in labels:
                self.stop_last_seen = at
            elif (self.stop_last_seen is not None and at-self.stop_last_seen >= 3
                  and at >= self.stop_until):
                self.stop_armed = True
            # Red wins if contradictory lights appear. Disappearance NEVER clears red.
            if 'red_light' in confirmed:
                self.red = True
            elif 'green_light' in confirmed and 'red_light' not in labels:
                self.red = False
                self.yellow = False
            if 'yellow_light' in confirmed:
                self.yellow = True
            if 'bump_sign' in confirmed:
                self.bump_until = at + self.BUMP_HOLD_S
            if 'parking_area' in confirmed:
                self.parked = True
            for limit in sorted(self.SPEED_PWM):
                if 'speed limit '+str(limit) in confirmed:
                    self.limit = limit
                    break

    def decision(self, now, selected_pwm, active=False):
        with self.lock:
            reason = ''
            if self.error:
                reason = 'Sign detector unavailable: '+self.error
            elif self.at is None or now-self.at > 2.0:
                reason = 'Waiting for fresh sign detection'
            elif active and self.stop_armed and self.streak.get('stop_sign', 0) >= 2:
                self.stop_armed = False
                self.stop_until = now+3.
            if not reason and now < self.stop_until:
                reason = 'STOP sign: %.1f s remaining' % (self.stop_until-now)
            if not reason and self.red:
                reason = 'Red light: waiting for green'
            # Yellow stops like red and stays latched until green (tested behaviour on the track).
            if not reason and self.yellow:
                reason = 'Yellow light: waiting for green'
            station_reason, factor, zone = self.station_rules(now)
            if not reason and station_reason:
                reason = station_reason
            # Parking sign: the autopilot pulls over to the right side and stops ('park').
            park = active and self.parked
            target = max(self.MIN_PWM, self.limit) if self.limit is not None else selected_pwm
            bump = now < self.bump_until
            if bump:
                target = min(target, self.BUMP_PWM)
            # The station can only lower speed, never raise it.
            if zone is not None:
                target = min(target, zone)
            if factor < 1.:
                target = max(1, round(target * factor))
            # Apply sign/yellow/station cap after boost; stops still override movement.
            capped = self.limit is not None or zone is not None or factor < 1. or bump
            cap = target if capped else 150
            return dict(hold=bool(reason), reason=reason, pwm_cap=cap, park=park, bump=bump,
                        target_pwm=target, speed_limit=self.limit, labels=self.labels[:], yellow=self.yellow)
