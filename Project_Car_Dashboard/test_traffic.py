import unittest
from traffic import TrafficPolicy
from autonomy import Autopilot


class Car:
    guarded=True
    steering=94
    clock_offset=0
    def __init__(self):self.commands=[]
    def stop(self):self.commands.append({'action':'stop'})
    def command(self,value):self.commands.append(value);self.steering=value['steering']


class TrafficTests(unittest.TestCase):
    def confirmed(self,p,labels,t):
        p.observe(labels,t-.1);p.observe(labels,t)

    def test_stop_three_seconds_and_no_repeat_while_visible(self):
        p=TrafficPolicy();self.confirmed(p,['stop_sign'],10)
        self.assertTrue(p.decision(10,60,True)['hold'])
        for t in (11,12,12.99):
            p.observe(['stop_sign'],t);self.assertTrue(p.decision(t,60,True)['hold'])
        p.observe(['stop_sign'],13)
        self.assertFalse(p.decision(13,60,True)['hold'])
        p.observe(['stop_sign'],20)
        self.assertFalse(p.decision(20,60,True)['hold'])
        p.observe([],24);self.confirmed(p,['stop_sign'],25)
        self.assertTrue(p.decision(25,60,True)['hold'])

    def test_red_latches_until_confirmed_green_and_red_wins(self):
        p=TrafficPolicy();self.confirmed(p,['red_light'],10)
        p.observe([],11);self.assertTrue(p.decision(11,60)['hold'])
        p.observe(['green_light'],12);self.assertTrue(p.decision(12,60)['hold'])
        p.observe(['green_light'],12.1);self.assertFalse(p.decision(12.1,60)['hold'])
        self.confirmed(p,['green_light','red_light'],13)
        self.assertTrue(p.decision(13,60)['hold'])

    def test_speed_yellow_and_stale(self):
        p=TrafficPolicy();self.confirmed(p,['speed limit 40'],10)
        self.assertEqual(p.decision(10,60)['pwm_cap'],40)
        self.confirmed(p,['yellow_light'],11)
        d=p.decision(11,60);self.assertTrue(d['hold']);self.assertIn('Yellow',d['reason'])
        self.confirmed(p,[],12)                              # yellow gone: still latched
        self.assertTrue(p.decision(12,60)['hold'])
        self.confirmed(p,['green_light'],13)                 # green releases it
        self.assertFalse(p.decision(13,60)['hold'])
        self.assertTrue(p.decision(16,60)['hold'])           # stale detection still holds

    def test_sign_numbers_select_exact_pwm(self):
        for value in (40,60,100,120):
            a,c,p=self.ready()
            self.confirmed(p,['speed limit '+str(value)],10.2)
            a.heartbeat(10.2);a.tick(c,10.2)
            self.assertEqual(c.commands[-1]['pwm'],value)

    def test_auto_accepts_150_rejects_151(self):
        a,c,p=self.ready()
        a.start(c,150,10)
        with self.assertRaises(ValueError):a.start(c,151,10)

    def ready(self):
        p=TrafficPolicy();p.observe([],10)
        a=Autopilot();a.traffic=p;c=Car()
        for _ in range(3):a.observe(dict(valid=True,steering=110),10)
        a.start(c,60,10)
        return a,c,p

    def test_stop_overrides_reverse_and_boost(self):
        a,c,p=self.ready();a.reverse_until=20;a.stall_boost=45
        self.confirmed(p,['stop_sign'],10.1);a.heartbeat(10.1);a.tick(c,10.1)
        self.assertEqual(c.commands[-1]['action'],'stop')
        self.assertIsNone(a.reverse_until);self.assertEqual(a.stall_boost,0)

    def test_release_checks_lane_before_movement(self):
        a,c,p=self.ready();self.confirmed(p,['stop_sign'],10.1);a.tick(c,10.1)
        a.observe(dict(valid=False,reason='lost'),13.1);a.heartbeat(13.1);p.observe(['stop_sign'],13.1)
        a.tick(c,13.1)
        self.assertEqual(c.commands[-1]['action'],'stop');self.assertIsNone(a.reverse_until)
        for _ in range(3):a.observe(dict(valid=True,steering=94),13.2)
        a.heartbeat(13.2);p.observe([],13.2);a.tick(c,13.2)
        self.assertEqual(c.commands[-1]['direction'],'forward')

    def test_speed_cap_applies_after_turn_boost(self):
        a,c,p=self.ready();self.confirmed(p,['speed limit 40'],10.2)
        a.heartbeat(10.2);a.tick(c,10.2)
        self.assertLessEqual(c.commands[-1]['pwm'],40)

    def test_watchdog_still_cancels_during_red(self):
        a,c,p=self.ready();self.confirmed(p,['red_light'],10.1);a.tick(c,10.1)
        a.observe(dict(valid=True,steering=94),11);p.observe(['red_light'],11);a.tick(c,11)
        self.assertFalse(a.active)


if __name__=='__main__':unittest.main()


class StationRuleTests(unittest.TestCase):
    """Verified station status messages (kind 5) applied by the car in Automatic."""
    def policy(self):
        from traffic import TrafficPolicy
        p=TrafficPolicy();p.observe([],100.);return p
    def msg(self,**f):
        v=dict(road_warning=0,zone_speed_pwm=0,traffic_light=0);v.update(f);return v
    def test_red_and_yellow_stop_until_green(self):
        for light in (1,2):
            p=self.policy();p.observe_station(self.msg(traffic_light=light),100.)
            d=p.decision(100.,80,active=True);self.assertTrue(d['hold'],d);self.assertIn('Station',d['reason'])
            p.observe_station(self.msg(traffic_light=0),101.)   # light gone: stays latched
            p.observe([],101.);self.assertTrue(p.decision(101.,80,active=True)['hold'])
            p.observe_station(self.msg(traffic_light=3),102.)   # green clears it
            p.observe([],102.);self.assertFalse(p.decision(102.,80,active=True)['hold'])
    def test_accident_and_obstacle_stop_works_and_slippery_slow(self):
        for warning,hold in ((2,True),(3,True),(1,False),(4,False)):
            p=self.policy();p.observe_station(self.msg(road_warning=warning),100.)
            d=p.decision(100.,80,active=True);self.assertEqual(d['hold'],hold,(warning,d))
            if not hold:self.assertEqual(d['target_pwm'],40);self.assertEqual(d['pwm_cap'],40)
    def test_zone_limit_only_lowers_speed(self):
        p=self.policy();p.observe_station(self.msg(zone_speed_pwm=60),100.)
        self.assertEqual(p.decision(100.,80)['target_pwm'],60)
        self.assertEqual(p.decision(100.,40)['target_pwm'],40)
    def test_stale_station_message_is_ignored(self):
        p=self.policy();p.observe_station(self.msg(traffic_light=1,zone_speed_pwm=40),100.)
        p.observe([],111.);d=p.decision(111.,80,active=True)
        self.assertFalse(d['hold'],d);self.assertEqual(d['target_pwm'],80)


class PhoneSignRuleTests(unittest.TestCase):
    """Bump, parking and the full set of speed-limit signs (23 Nov 2026)."""
    def confirmed(self,p,labels,t):
        p.observe(labels,t-.1);p.observe(labels,t)
    def test_every_speed_sign_selects_its_pwm_with_minimum_40(self):
        for n in (10,20,30,40,50,60,70,80,90,100,110,120,130):
            p=TrafficPolicy();self.confirmed(p,['speed limit %d'%n],10)
            d=p.decision(10,80);self.assertEqual(d['target_pwm'],max(40,n),n);self.assertFalse(d['hold'])
    def test_bump_slows_to_50_and_stays_3_seconds(self):
        p=TrafficPolicy();self.confirmed(p,['bump_sign'],10)
        self.assertEqual(p.decision(10,80)['target_pwm'],50)
        self.confirmed(p,[],12);self.assertEqual(p.decision(12,80)['pwm_cap'],50)
        self.confirmed(p,[],13.5);self.assertEqual(p.decision(13.5,80)['target_pwm'],80)
    def drive(self,a,c,p,t,offset,heading=0.):
        lane=dict(offset=offset,heading_deg=heading,steer_deg=0.,target_u=offset,target_z=.6,left_u=-.5-offset,right_u=.5-offset,width=1.)
        a.observe(dict(valid=True,steering=94,reason='ok',lane=lane),t);a.heartbeat(t);self.confirmed(p,['parking_area'],t);a.tick(c,t)
    def start_parking(self):
        p=TrafficPolicy();a=Autopilot();a.traffic=p;c=Car()
        for t in (10,10.05,10.1):a.observe(dict(valid=True,steering=94,reason='ok'),t)
        p.observe([],10.1);a.start(c,60,10.1);return p,a,c,10.1
    def last_drive(self,c):
        return [x for x in c.commands if isinstance(x,dict) and x.get('action')=='drive'][-1]
    def test_parking_passes_the_sign_then_glides_right_then_straightens_and_stops(self):
        from autonomy import PARK_SHIFT,PARK_PWM,PARK_PASS_S,PARK_RAMP_S
        p,a,c,t=self.start_parking();t0=t
        while t<t0+PARK_PASS_S-.15:             # 1) passing the sign: keeps straight, slow
            t+=.13;self.drive(a,c,p,t,0.)
        self.assertIn('passing',a.status);self.assertGreaterEqual(self.last_drive(c)['steering'],92)
        self.assertLessEqual(self.last_drive(c)['pwm'],PARK_PWM)
        angles=[]
        while t<t0+PARK_PASS_S+PARK_RAMP_S-.1:  # 2) gliding: steers right, gently at first
            t+=.13;self.drive(a,c,p,t,0.);angles.append(self.last_drive(c)['steering'])
        self.assertIn('gliding',a.status);self.assertLess(min(angles),92)
        self.assertGreater(angles[0],min(angles))   # starts gently, not a sharp turn
        for k in range(12):                     # 3) beside the line and straight: stops, ends Automatic
            t+=.13;self.drive(a,c,p,t,-PARK_SHIFT)
        self.assertFalse(a.active);self.assertIn('right line',a.status);self.assertEqual(c.commands[-1],{'action':'stop'})
    def test_parking_does_not_stop_early_even_if_already_beside_the_line(self):
        from autonomy import PARK_SHIFT,PARK_PASS_S
        p,a,c,t=self.start_parking()
        for k in range(int(PARK_PASS_S/.13)):  # already in the parking position while passing the sign
            t+=.13;self.drive(a,c,p,t,-PARK_SHIFT)
        self.assertTrue(a.active)
    def test_parking_keeps_going_through_a_short_lane_dropout(self):
        from autonomy import PARK_HOLD_S
        p,a,c,t=self.start_parking()
        for k in range(10):
            t+=.13;self.drive(a,c,p,t,0.)
        sent=len(c.commands)
        for k in range(int(PARK_HOLD_S/.13)-1):  # lane hidden briefly: still driving
            t+=.13;a.observe(dict(valid=False,reason='hidden'),t);a.heartbeat(t);self.confirmed(p,['parking_area'],t);a.tick(c,t)
        self.assertTrue(a.active);self.assertGreater(len(c.commands),sent);self.assertEqual(self.last_drive(c)['direction'],'forward')
        for k in range(10):                      # hidden too long: stops where it is
            t+=.13;a.observe(dict(valid=False,reason='hidden'),t);a.heartbeat(t);self.confirmed(p,['parking_area'],t);a.tick(c,t)
        self.assertFalse(a.active);self.assertIn('lane lost',a.status)
    def test_parking_has_a_time_limit_and_new_start_clears_it(self):
        from autonomy import PARK_MAX_S
        p=TrafficPolicy();a=Autopilot();a.traffic=p;c=Car()
        for t in (10,10.05,10.1):a.observe(dict(valid=True,steering=94,reason='ok'),t)
        p.observe([],10.1);a.start(c,60,10.1);t=10.1
        while t<10.1+PARK_MAX_S+2 and a.active:
            t+=.13;self.drive(a,c,p,t,0.)
        self.assertFalse(a.active);self.assertIn('time limit',a.status)
        p.observe([],t+1);p.observe([],t+1.1)
        for k in (2,2.05,2.1):a.observe(dict(valid=True,steering=94,reason='ok'),t+k)
        a.start(c,60,t+2.1);self.assertFalse(p.parked);self.assertIsNone(a.parking_since)
