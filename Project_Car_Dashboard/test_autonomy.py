import unittest,time
import cv2
import numpy as np
from autonomy import Autopilot,detect_lane

class Car:
    guarded=True;steering=94;clock_offset=0
    def __init__(self):self.commands=[];self.pwm=0
    def stop(self):self.pwm=0;self.commands.append('stop')
    def command(self,msg):self.commands.append(msg);self.pwm=msg['pwm'];self.steering=msg['steering']

class AutomaticTests(unittest.TestCase):
    def ready(self):
        a=Autopilot();c=Car()
        for _ in range(3):a.observe(dict(valid=True,steering=110),10)
        a.start(c,50,10);return a,c
    def test_blank_and_single_line_rejected(self):
        f=np.zeros((240,320,3),dtype=np.uint8)
        self.assertFalse(detect_lane(f)['valid'])
        cv2.line(f,(50,230),(135,125),(255,255,255),8)
        self.assertFalse(detect_lane(f)['valid'])
    def calibrated_lane(self,floor,paint,u0=0.):
        # Straight lane drawn with the calibrated camera model (boundaries at u0 +/- 0.5 lane widths).
        from autonomy import CAL
        f=np.full((240,320,3),floor,dtype=np.uint8)
        for u in (u0-.5,u0+.5):
            pts=[(int(CAL['xv']+CAL['k']*(y-CAL['yh'])*(u+CAL['c0'])),y) for y in (232,130)]
            cv2.line(f,pts[0],pts[1],(paint,)*3,8)
        return f
    def test_center_lane(self):
        d=detect_lane(self.calibrated_lane(0,255));self.assertTrue(d['valid']);self.assertLessEqual(abs(d['steering']-94),2)
    def test_offset_lane_steers_back(self):
        # Car right of centre (lane centre at -0.2) must steer left; left of centre must steer right.
        self.assertGreater(detect_lane(self.calibrated_lane(230,25,-.2))['steering'],98)
        self.assertLess(detect_lane(self.calibrated_lane(230,25,.2))['steering'],90)
    def test_dim_lane_and_parallel_boundaries(self):
        for brightness,points in [(120,((50,230,135,125),(270,230,185,125))),
                                  (255,((65,230,65,125),(255,230,255,125)))]:
            frame=np.full((240,320,3),20,dtype=np.uint8)
            for x1,y1,x2,y2 in points:
                cv2.line(frame,(x1,y1),(x2,y2),(brightness,)*3,8)
            self.assertTrue(detect_lane(frame)['valid'])
    def test_dark_lane_on_light_floor(self):
        result=detect_lane(self.calibrated_lane(230,25))
        self.assertTrue(result['valid'])
        self.assertLessEqual(abs(result['steering']-94),2)
    def test_shallow_camera_angle(self):
        frame=np.full((240,320,3),230,dtype=np.uint8)
        cv2.line(frame,(5,230),(110,165),(25,)*3,7)
        cv2.line(frame,(315,230),(210,165),(25,)*3,7)
        self.assertTrue(detect_lane(frame)['valid'])
    def test_upper_scene_clutter_ignored(self):
        frame=np.full((240,320,3),230,dtype=np.uint8)
        cv2.line(frame,(20,130),(130,10),(20,)*3,10)
        cv2.line(frame,(300,130),(190,10),(20,)*3,10)
        self.assertFalse(detect_lane(frame)['valid'])
    def test_glare_and_low_contrast_rejected(self):
        frame=np.zeros((240,320,3),dtype=np.uint8)
        frame[120:]=255
        self.assertFalse(detect_lane(frame)['valid'])
        frame[:]=100
        cv2.line(frame,(50,230),(135,125),(110,)*3,8)
        cv2.line(frame,(270,230),(185,125),(110,)*3,8)
        self.assertFalse(detect_lane(frame)['valid'])
    def test_curved_broken_markings(self):
        frame=np.full((240,320,3),230,dtype=np.uint8)
        for offset in (0,170):
            points=[]
            for y in range(140,231):
                x=int(45+offset+.004*(y-180)**2)
                points.append((x,y))
            cv2.polylines(frame,[np.array(points,np.int32)],False,(20,)*3,8)
        frame[180:188]=230
        self.assertTrue(detect_lane(frame)['valid'])
    def test_captured_track_regression(self):
        from pathlib import Path
        frame=cv2.imread(str(Path(__file__).parent/'images/lane_curve_before.jpg'))
        self.assertIsNotNone(frame)
        self.assertTrue(detect_lane(frame)['valid'])
    def test_reported_stop_short_visible_boundary(self):
        from pathlib import Path
        frame=cv2.imread(str(Path(__file__).parent/'images/reported_stop_crop.png'))
        self.assertIsNotNone(frame)
        self.assertTrue(detect_lane(frame)['valid'])
    def test_recorded_failed_sequence(self):
        from pathlib import Path
        root=Path(__file__).parent/'results/lane_sequence_20261108'
        for index in (0,19,38,57,76,95,114,133,152,171,190,209,229):
            frame=cv2.imread(str(root/f'{index:04d}.jpg'))
            self.assertIsNotNone(frame)
            self.assertTrue(detect_lane(frame)['valid'],str(index))
    def test_third_reported_position(self):
        from pathlib import Path
        frame=cv2.imread(str(Path(__file__).parent/'images/reported_stop_third.png'))
        self.assertTrue(detect_lane(frame)['valid'])
    def test_clipped_border_not_a_lane(self):
        frame=np.full((240,320,3),230,dtype=np.uint8)
        cv2.rectangle(frame,(0,140),(8,239),(20,)*3,-1)
        cv2.line(frame,(270,230),(185,140),(20,)*3,8)
        self.assertFalse(detect_lane(frame)['valid'])
    def test_stale_camera_latches_stop(self):
        from autonomy import STEER_STEP
        a,c=self.ready();a.tick(c,10.1);self.assertGreaterEqual(c.pwm,50);self.assertEqual(c.steering,94+STEER_STEP)
        a.tick(c,10.6);self.assertFalse(a.active);self.assertEqual(c.pwm,0)
        a.observe(dict(valid=True,steering=94),10.7);a.tick(c,10.7);self.assertEqual(c.pwm,0)
    def test_heartbeat_loss(self):
        a,c=self.ready();a.observe(dict(valid=True,steering=94),10.9);a.tick(c,10.9)
        self.assertFalse(a.active);self.assertEqual(c.pwm,0)
    def test_bad_start_and_loss(self):
        a=Autopilot();c=Car()
        with self.assertRaises(ValueError):a.start(c,50,10)
        a,c=self.ready()
        with self.assertRaises(ValueError):a.start(c,151,10)
        a.observe(dict(valid=False),10.1);a.tick(c,10.1);self.assertTrue(a.active);self.assertEqual(c.pwm,0)
    def test_brief_loss_stops_then_three_frames_resume(self):
        a,c=self.ready();a.tick(c,10.1)
        a.observe(dict(valid=False),10.2);a.tick(c,10.2)
        self.assertEqual(c.pwm,0);self.assertTrue(a.active)
        for now in (10.3,10.4):
            a.observe(dict(valid=True,steering=94),now);a.tick(c,now)
            self.assertEqual(c.pwm,0)
        a.observe(dict(valid=True,steering=94),10.5);a.tick(c,10.5)
        self.assertEqual(c.pwm,50)
    def test_recovery_timeout_requires_explicit_restart(self):
        a,c=self.ready();a.observe(dict(valid=False),10.1);a.tick(c,10.1)
        for now in (10.6,11.1,11.6,12.2):
            a.heartbeat(now);a.observe(dict(valid=False),now);a.tick(c,now)
        self.assertFalse(a.active);self.assertEqual(c.pwm,0)
        for now in (12.3,12.4,12.5):a.observe(dict(valid=True,steering=94),now)
        a.tick(c,12.5);self.assertEqual(c.pwm,0)
    def test_heartbeat_cannot_restart(self):
        a,c=self.ready();a.cancel(c);a.heartbeat(10.2);a.tick(c,10.2)
        self.assertFalse(a.active);self.assertEqual(c.pwm,0)

class StopReasonTests(unittest.TestCase):
    def ready(self):
        a=Autopilot();c=Car()
        for _ in range(3):a.observe(dict(valid=True,steering=94,reason='ok'),10)
        a.start(c,40,10);return a,c
    def test_each_stop_records_specific_reason(self):
        for name,setup,expected in [
            ('heartbeat',lambda a,c:a.tick(c,11.0),'Stopped: app heartbeat lost'),
            ('camera',lambda a,c:(a.heartbeat(10.7),a.tick(c,10.7)),'Stopped: camera stale'),
        ]:
            a,c=self.ready();setup(a,c)
            self.assertFalse(a.active,name);self.assertEqual(a.events[-1]['kind'],'stop');self.assertEqual(a.events[-1]['reason'],expected)
            self.assertEqual(c.commands[-1],'stop')
    def test_pause_then_timeout_logged_with_lane_reason(self):
        a,c=self.ready();a.tick(c,10.1)
        a.observe(dict(valid=False,reason='Two supported lane tracks required'),10.2);a.heartbeat(10.2);a.tick(c,10.2)
        self.assertEqual(a.events[-1]['kind'],'pause');self.assertIn('Two supported',a.events[-1]['reason'])
        self.assertEqual(c.pwm,0)
        t=10.2
        while a.active:
            t+=.1;a.observe(dict(valid=False,reason='Two supported lane tracks required'),t);a.heartbeat(t);a.tick(c,t)
        self.assertEqual(a.events[-1]['reason'],'Stopped: lane recovery timed out');self.assertGreaterEqual(a.events[-1]['run_s'],2)
        self.assertEqual([e['seq'] for e in a.events],list(range(1,len(a.events)+1)))

class DriftRecoveryTests(unittest.TestCase):
    """Recorded 2026-11-12 runs with the ground-plane calibration from the straight snapshot."""
    R1='results/lane_run_20261112/';R2='results/lane_run_20261112b/'
    def frame(self,path):
        f=cv2.imread(path);self.assertIsNotNone(f,path);return f
    def test_calibration_frame_is_straight_and_centred(self):
        d=detect_lane(self.frame('results/lane_cal_20261112/straight.jpg'))
        # The right line hooks at the far end of this straight, so allow a small right bias.
        self.assertTrue(d['valid']);self.assertLessEqual(abs(d['steering']-94),5)
        self.assertLess(abs(d['lane']['offset']),.05);self.assertLess(abs(d['lane']['heading_deg']),8);self.assertLess(abs(d['lane']['width']-1),.1)
    def test_run2_turns_right_into_bend_progressively(self):
        # 12 Nov: one law held 92-99 here and drove past the bend, the next went straight to
        # full lock (70) and cut the inner line. Pursuit turns in gradually as the bend nears.
        angles=[detect_lane(self.frame(self.R2+n+'.jpg'))['steering'] for n in ('00','12','18','21')]
        self.assertTrue(all(76<=a<94 for a in angles),angles);self.assertLess(angles[-1],angles[0],angles)
    def test_boundary_running_off_the_image_still_counts(self):
        # The right marking leaves through the right image border here; its inner edge is still visible.
        d=detect_lane(self.frame(self.R2+'21.jpg'))
        self.assertTrue(d['valid'],d['reason']);self.assertGreater(d['lane']['right_u'],.3)
    def test_run1_never_steers_into_close_inner_line(self):
        d=detect_lane(self.frame(self.R1+'39.jpg'))
        self.assertTrue(d['valid'],d['reason']);self.assertLess(d['lane']['right_u'],.2);self.assertGreaterEqual(d['steering'],94)
    def test_recorded_runs_keep_both_boundaries(self):
        # Both 12 Nov runs ended with the lane lost; every saved frame of each now has two boundaries.
        import glob
        for run in ('run_20261112_132313_289_pause','run_20261112_133334_445_pause'):
            files=sorted(glob.glob('results/pi_logs/logs/'+run+'/*_raw.jpg'));self.assertEqual(len(files),40)
            for path in files:self.assertTrue(detect_lane(self.frame(path))['valid'],path)


class SingleBoundaryTests(unittest.TestCase):
    """In a bend the inner marking leaves the camera view, so one boundary is the normal case there."""
    def lane(self,sides=(-1,1),u0=0.):
        from autonomy import CAL
        f=np.full((240,320,3),232,dtype=np.uint8)
        for side in sides:
            pts=[(int(CAL['xv']+CAL['k']*(y-CAL['yh'])*(u0+side*.565+CAL['c0'])),y) for y in (239,128)]
            cv2.line(f,pts[0],pts[1],(28,)*3,8)
        return f
    def start(self):
        a=Autopilot();c=Car();two=detect_lane(self.lane());self.assertTrue(two['valid'])
        for t in (10,10.06,10.12):a.observe(two,t)
        a.start(c,40,10.12);a.heartbeat(10.12);a.tick(c,10.12);return a,c
    def run_frames(self,a,c,sample,t,until):
        while t<until and a.active:
            t+=.13;a.observe(sample,t);a.heartbeat(t);a.tick(c,t)
        return t
    def test_one_boundary_is_reported_with_the_lane_centre_beside_it(self):
        for side,name in ((-1,'left'),(1,'right')):
            d=detect_lane(self.lane((side,),u0=-.1*side))
            self.assertFalse(d['valid']);self.assertEqual(d['single']['side'],name)
            self.assertLess(abs(d['single']['offset']+.1*side),.16,d['single']);self.assertLessEqual(abs(d['single']['steering']-(94+4*side)),4)
    def test_keeps_driving_on_one_boundary_then_bounded(self):
        from autonomy import SINGLE_LINE_S
        a,c=self.start();one=detect_lane(self.lane((-1,)))
        t=self.run_frames(a,c,one,10.12,10.12+SINGLE_LINE_S-.5)
        self.assertTrue(a.active);self.assertGreater(c.pwm,0);self.assertIn('single',[e['kind'] for e in a.events])
        self.assertNotIn('pause',[e['kind'] for e in a.events])
        self.run_frames(a,c,one,t,10.12+SINGLE_LINE_S+.5)
        # Past the limit it no longer follows the line: it backs up to look again.
        self.assertEqual(a.events[-1]['kind'],'reverse');self.assertEqual(c.commands[-1]['direction'],'reverse')
    def test_boundary_that_jumps_is_not_followed(self):
        a,c=self.start();t=self.run_frames(a,c,detect_lane(self.lane((-1,))),10.12,11.)
        self.assertGreater(c.pwm,0)
        self.run_frames(a,c,detect_lane(self.lane((-1,),u0=.3)),t,t+.2)      # a different line 0.3 lane widths away
        self.assertEqual(c.pwm,0);self.assertEqual(c.commands[-1],'stop')
    def test_wrong_side_or_no_history_stops(self):
        a,c=self.start()
        bad=dict(valid=False,reason='Only right boundary visible',single=dict(side='right',u=-.9,steering=110,steer_deg=-16.,offset=0.,support=9))
        a.observe(bad,10.3);a.heartbeat(10.3);a.tick(c,10.3)
        self.assertEqual(c.commands[-1],'stop')
        self.assertIsNone(Autopilot().single_steering(5))
    def test_start_still_requires_two_boundaries(self):
        a=Autopilot();c=Car();one=detect_lane(self.lane((-1,)))
        for t in (1,1.1,1.2):a.observe(one,t)
        with self.assertRaises(ValueError):a.start(c,40,1.2)


class ClosedLoopTests(unittest.TestCase):
    """Simulated driving (lane_sim.py): rendered camera -> detect_lane -> Autopilot -> bicycle car."""
    def test_recentres_on_a_straight(self):
        import lane_sim
        track=lane_sim.Track(lane_sim.stadium(straight=30.))
        for offset,heading in ((.25,0),(-.25,-8)):
            r=lane_sim.summary(lane_sim.drive(track=track,seconds=60.,start_offset=offset,start_heading_deg=heading),settle=30.)
            self.assertTrue(r['active'],r);self.assertLess(r['worst'],.04,r);self.assertLess(abs(r['mean']),.02,r)
    def test_laps_both_ways_without_leaving_the_lane_or_stopping(self):
        import lane_sim
        for clockwise in (True,False):
            r=lane_sim.summary(lane_sim.drive(track=lane_sim.Track(lane_sim.stadium(clockwise=clockwise)),seconds=200.))
            self.assertTrue(r['active'],r);self.assertEqual(r['pauses'],0,r);self.assertEqual(r['reverses'],0,r);self.assertLess(r['worst'],.33,r)
            self.assertLess(r['body'],.6,r)      # no corner of the body beyond the marking
    def test_steering_trim_does_not_push_the_car_to_one_side(self):
        import lane_sim
        r=lane_sim.summary(lane_sim.drive(track=lane_sim.Track(lane_sim.stadium(straight=30.)),seconds=70.,trim_deg=4.),settle=40.)
        self.assertLess(abs(r['mean']),.05,r)
    def test_front_swings_wide_so_the_rear_stays_off_the_inner_line(self):
        # 14 Nov 12:15 overhead video: front in the lane, rear riding the inner line in every turn.
        import lane_sim,autonomy
        with_swing=lane_sim.summary(lane_sim.drive(seconds=120.))
        saved=autonomy.SWING;autonomy.SWING=0.
        try:without=lane_sim.summary(lane_sim.drive(seconds=120.))
        finally:autonomy.SWING=saved
        self.assertGreater(without['body'],.6,without);self.assertLess(with_swing['body'],without['body']-.07,(with_swing,without))
    def test_no_swing_on_a_straight(self):
        a=Autopilot();t=0.
        while t<5:t+=.12;angle=a.filtered_angle(0.,0.,now=t,target=(0.,.6))
        self.assertEqual(angle,94);self.assertAlmostEqual(a.last_control['swing'],0.)
    def test_bend_tighter_than_the_steering_lock_is_taken_by_backing_up(self):
        # Radius 1.1 lane widths is tighter than the car can turn (about 1.4). 14 Nov it ran wide and stopped.
        import lane_sim
        r=lane_sim.summary(lane_sim.drive(track=lane_sim.Track(lane_sim.stadium(radius=1.1)),seconds=260.))
        self.assertTrue(r['active'],r);self.assertGreater(r['reverses'],0,r);self.assertLess(r['worst'],.35,r)
    def test_previous_controller_left_the_lane_in_the_same_bend(self):
        # Documents the fault this rewrite fixes: the 12 Nov law ends up over the inner line.
        import lane_sim
        old=lane_sim.load_module('results/backups/autonomy.py.20261114','autonomy_20261112')
        r=lane_sim.summary(lane_sim.drive(module=old,seconds=200.))
        self.assertFalse(r['active'],r);self.assertGreater(r['worst'],.5,r)


class TurnPowerTests(unittest.TestCase):
    """14 Nov: at PWM 50 the car stalled at full steering in a sharp bend and sat there until the run timed out."""
    def pilot(self):
        a=Autopilot();a.pwm=50;return a
    def test_more_power_when_steering_and_full_servo_range(self):
        from autonomy import servo_angle,STEER_MIN,STEER_MAX
        a=self.pilot();a.sample=dict(lane=dict(offset=0.,steer_deg=0.))
        self.assertEqual(a.drive_pwm(94,0.),50);self.assertGreater(a.drive_pwm(64,0.),70)
        self.assertEqual(servo_angle(60.),STEER_MIN);self.assertEqual(servo_angle(-60.),STEER_MAX)
        self.assertLessEqual(STEER_MIN,66);self.assertGreaterEqual(STEER_MAX,122)
    def test_stalled_in_a_turn_adds_power_until_it_moves(self):
        from autonomy import STALL_MAX,PWM_MAX
        a=self.pilot();a.sample=dict(single=dict(offset=-.01,steer_deg=20.3));t=0.;seen=[]
        while t<20:t+=.12;seen.append(a.drive_pwm(70,t))
        self.assertGreater(seen[-1],seen[0]+30);self.assertEqual(a.stall_boost,STALL_MAX);self.assertLessEqual(max(seen),PWM_MAX)
        moving=a.stall_boost
        for i in range(40):
            t+=.12;a.sample=dict(single=dict(offset=-.01+.05*i,steer_deg=20.3-2*i));a.drive_pwm(70,t)
        self.assertLess(a.stall_boost,moving)
    def test_no_stall_boost_when_driving_straight(self):
        a=self.pilot();a.sample=dict(lane=dict(offset=0.,steer_deg=0.));t=0.
        while t<20:t+=.12;p=a.drive_pwm(95,t)
        self.assertEqual(a.stall_boost,0);self.assertLessEqual(p,52)


class ReverseRetryTests(unittest.TestCase):
    def driving(self,steering=70):
        a=Autopilot();c=Car();ok=dict(valid=True,steering=steering,reason='ok')
        for t in (10,10.06,10.12):a.observe(ok,t)
        a.start(c,50,10.12);t=10.12
        while a.commands_sent<12:
            t+=.13;a.observe(ok,t);a.heartbeat(t);a.tick(c,t)
        return a,c,t
    def step(self,a,c,sample,t,seconds):
        end=t+seconds
        while t<end and a.active:
            t+=.13;a.observe(sample,t);a.heartbeat(t);a.tick(c,t)
        return t
    def test_lane_lost_while_driving_backs_up_with_wheels_reversed_then_stops(self):
        from autonomy import REVERSE_S
        a,c,t=self.driving(70);self.assertLess(c.steering,80)          # was turning hard right
        lost=dict(valid=False,reason='Two supported lane tracks required')
        t=self.step(a,c,lost,t,.5)
        self.assertEqual(a.events[-1]['kind'],'reverse')
        self.assertEqual(c.commands[-1]['direction'],'reverse');self.assertGreater(c.commands[-1]['steering'],104)   # wheels left
        t=self.step(a,c,lost,t,REVERSE_S)
        self.assertEqual(c.pwm,0);self.assertTrue(a.active)                # stopped, looking again
        self.step(a,c,lost,t,2.5)
        self.assertFalse(a.active);self.assertEqual(c.pwm,0)               # nothing found: give up as before
    def test_after_backing_up_a_good_view_resumes_forward(self):
        from autonomy import REVERSE_S
        a,c,t=self.driving(70)
        t=self.step(a,c,dict(valid=False,reason='lost'),t,REVERSE_S+.6)
        t=self.step(a,c,dict(valid=True,steering=80,reason='ok'),t,1.)
        self.assertTrue(a.active);self.assertEqual(c.commands[-1]['direction'],'forward')
    def test_back_ups_are_limited(self):
        from autonomy import REVERSE_TRIES,REVERSE_S
        a,c,t=self.driving(70)
        for _ in range(REVERSE_TRIES+2):
            if not a.active:break
            t=self.step(a,c,dict(valid=False,reason='lost'),t,REVERSE_S+.6)
            t=self.step(a,c,dict(valid=True,steering=70,reason='ok'),t,1.)
        self.assertEqual(sum(e['kind']=='reverse' for e in a.events),REVERSE_TRIES)
    def test_boundary_dead_ahead_triggers_back_up_and_heartbeat_loss_still_stops(self):
        a,c,t=self.driving(94)
        wide=dict(valid=True,steering=70,reason='ok',lane=dict(offset=.4,steer_deg=30.,left_u=-.05,right_u=.9,width=1.))
        t+=.13;a.observe(wide,t);a.heartbeat(t);a.tick(c,t)
        self.assertEqual(a.events[-1]['kind'],'reverse')
        a.observe(wide,t+.5);a.tick(c,t+1.0)                              # no heartbeat for 1 s
        self.assertFalse(a.active);self.assertEqual(c.pwm,0)
    def test_no_back_up_before_the_car_is_really_driving(self):
        a=Autopilot();c=Car()
        for t in (10,10.06,10.12):a.observe(dict(valid=True,steering=94),t)
        a.start(c,50,10.12);a.observe(dict(valid=False),10.2);a.heartbeat(10.2);a.tick(c,10.2)
        self.assertEqual(c.pwm,0);self.assertEqual(a.events[-1]['kind'],'pause')


class IntegralTests(unittest.TestCase):
    def test_persistent_offset_builds_bounded_correction(self):
        from autonomy import I_LIMIT
        a=Autopilot();first=a.filtered_angle(0.,.1,now=0.)
        t=0.
        while t<30:t+=.12;last=a.filtered_angle(0.,.1,now=t)
        # Lane centre persistently to the right -> steer progressively more right, capped.
        self.assertLess(last,first);self.assertAlmostEqual(a.integral,I_LIMIT)
    def test_integral_resets_on_start(self):
        a=Autopilot();c=Car();a.integral=7.
        for t in (1,1.1,1.2):a.observe(dict(valid=True,steering=94),t)
        a.start(c,40,1.2);self.assertEqual(a.integral,0.)

if __name__=='__main__':unittest.main()


class SignOcclusionTests(unittest.TestCase):
    """A sign held up in front of the camera must not steer the car."""
    def lane(self,offset):
        return dict(valid=True,steering=94,reason='ok',lane=dict(offset=offset,heading_deg=0.,steer_deg=0.,width=1.))
    def test_lost_lane_while_sign_in_view_keeps_last_lane_briefly(self):
        from autonomy import HOLD_S
        a=Autopilot();a.observe(self.lane(.05),10.)
        a.observe(dict(valid=False,reason='x',occluded=True),10.2)
        self.assertTrue(a.sample['valid']);self.assertTrue(a.sample.get('held'));self.assertEqual(a.sample['lane']['offset'],.05)
        a.observe(dict(valid=False,reason='x',occluded=True),10.+HOLD_S+.1)
        self.assertFalse(a.sample['valid'])
    def test_jump_while_sign_in_view_is_ignored_small_change_accepted(self):
        a=Autopilot();a.observe(self.lane(0.),10.)
        a.observe(dict(self.lane(.4),occluded=True),10.1);self.assertTrue(a.sample.get('held'))
        a.observe(dict(self.lane(.05),occluded=True),10.2);self.assertFalse(a.sample.get('held'));self.assertEqual(a.sample['lane']['offset'],.05)
    def test_no_sign_means_no_hold(self):
        a=Autopilot();a.observe(self.lane(0.),10.)
        a.observe(dict(valid=False,reason='x'),10.1);self.assertFalse(a.sample['valid'])
    def test_sign_area_is_masked_out_of_the_lane_picture(self):
        from autonomy import sign_mask
        m=sign_mask((240,320),[[200,100,40,40]],(360,480))
        self.assertFalse(m[100,150]);self.assertTrue(m[230,10])

