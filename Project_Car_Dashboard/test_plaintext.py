import sys
import unittest
from unittest.mock import Mock
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'V2X_Communication'))
from v2x.plaintext import PlainEndpoint,split_plain
from v2x.protocol import telemetry,split_frame,header,encode_payload
from v2x.radio import tx_line,rx_line


class PlainTests(unittest.TestCase):
    def test_crypto_loss_switches_radio_without_motor_commands(self):
        from server import Dashboard
        d=Dashboard.__new__(Dashboard)
        d.communication_mode='secure';d.fpga_link=Mock();d.station_process=Mock()
        d.send_agent=Mock();d.event=Mock()
        d.use_plaintext('service offline')
        self.assertEqual(d.communication_mode,'plaintext')
        d.send_agent.assert_called_once_with(dict(action='radio_mode',mode='plaintext'))
        self.assertIn('radio_mode',d.station_process.stdin.write.call_args.args[0])
        d.use_plaintext('again')
        self.assertEqual(d.send_agent.call_count,1)

    def test_both_directions_and_transport(self):
        a,b=PlainEndpoint(1,2),PlainEndpoint(2,1)
        for sender,receiver in ((a,b),(b,a)):
            data=telemetry(role=sender.node_id)
            frame=sender.seal(1,data,10000)
            self.assertEqual(len(frame),80)
            self.assertEqual(frame[32:64],encode_payload(data))
            self.assertEqual(receiver.open(frame,10000)['payload'],data)
            self.assertEqual(rx_line(b'RX 001122334455 '+frame.hex().encode()),frame)
            self.assertTrue(tx_line(frame).startswith(b'TX '))
            with self.assertRaises(ValueError):split_frame(frame)

    def test_no_secure_frame_accepted_as_plain(self):
        frame=header(1,1,1,2,1,10000)+encode_payload(telemetry())+bytes(16)
        with self.assertRaises(ValueError):PlainEndpoint(2,1).open(frame,10000)

    def test_malformed_duplicate_wrong_peer_and_expired(self):
        frame=PlainEndpoint(1,2).seal(1,telemetry(),10000)
        with self.assertRaises(ValueError):split_plain(frame[:-1])
        with self.assertRaises(ValueError):split_plain(frame[:-1]+b'x')
        with self.assertRaises(ValueError):PlainEndpoint(3,1).open(frame,10000)
        with self.assertRaises(ValueError):PlainEndpoint(2,1).open(frame,30000)
        b=PlainEndpoint(2,1);b.open(frame,10000)
        with self.assertRaises(ValueError):b.open(frame,10000)


if __name__=='__main__':unittest.main()
