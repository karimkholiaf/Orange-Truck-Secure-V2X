import time, unittest
from agent import Car
class Serial:
    in_waiting=1
    def __init__(self,line):self.line=line
    def readline(self):return self.line
class RangeTests(unittest.TestCase):
    def car(self,line):
        c=Car.__new__(Car);c.serial=Serial(line);c.last_drive=0;c.ranges={}
        c.guarded=True;c.direction='stopped';c.pwm=0;c.steering=94;c.controller_ack=None;c.last_reply=''
        return c
    def test_valid_and_no_echo(self):
        c=self.car(b'RANGE 3 25\n');c.tick();self.assertEqual(c.state()['ultrasonics']['3']['cm'],25)
        c.serial=Serial(b'RANGE 3 -1\n');c.tick();self.assertIsNone(c.state()['ultrasonics']['3']['cm'])
    def test_stale_is_not_clear(self):
        c=self.car(b'RANGE 1 100\n');c.tick();c.ranges[1]['at']=time.monotonic()-2
        self.assertFalse(c.state()['ultrasonics']['1']['fresh']);self.assertIsNone(c.state()['ultrasonics']['1']['cm'])
    def test_invalid_channels_and_ranges(self):
        for line in (b'RANGE 6 12',b'RANGE 1 999',b'RANGE x 25',b'RANGE 1 0'):
            c=self.car(line);c.tick();self.assertEqual(c.ranges,{})
if __name__=='__main__':unittest.main()
