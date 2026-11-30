import json
from pathlib import Path
import socket
import struct
import sys
import tempfile
import threading
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from v2x import protocol as p
from v2x.endpoint import Endpoint
from v2x.state import State
from v2x.hps_service import Server,ModelBackend
from v2x.rpc import HpsClient,read,write
from v2x.radio import LineDecoder,tx_line,rx_line

# PUBLIC TEST KEY ONLY. Never provision this for real traffic.
KEY=bytes.fromhex('000102030405060708090a0b0c0d0e0f')
NOW=1804500000000


class StackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=Server(('127.0.0.1',0),ModelBackend())
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()
        cls.client=HpsClient(cls.server.server_address[1],allow_model=True)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join()

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.a=State.initialize(Path(self.temp.name)/'a.sqlite')
        self.b=State.initialize(Path(self.temp.name)/'b.sqlite')
        self.car=Endpoint(1,2,1,KEY,self.a,self.client)
        self.station=Endpoint(2,1,1,KEY,self.b,self.client)

    def tearDown(self):
        self.a.close();self.b.close();self.temp.cleanup()

    def frame(self):
        return self.car.seal(p.AWARENESS,p.telemetry(synthetic=True,speed_cms=125,heading_cdeg=9000),NOW)

    def test_layout_and_unknown_sensors(self):
        self.assertEqual((p.HEADER.size,p.PAYLOAD.size),(32,32))
        value=p.telemetry()
        self.assertEqual(p.decode_payload(p.encode_payload(value),1),value)
        self.assertEqual(value['flags'],0)

    def test_bidirectional_rpc_and_receipt(self):
        frame=self.frame();self.assertEqual(len(frame),80)
        decoded=self.station.open(frame,NOW)
        self.assertEqual(decoded['payload']['speed_cms'],125)
        receipt=p.telemetry(role=2,reference_sender=1,reference_sequence=1)
        reply=self.station.seal(p.RECEIPT,receipt,NOW)
        self.assertEqual(self.car.open(reply,NOW)['payload'],receipt)
        self.assertNotEqual(p.iv_for(frame[:32]),p.iv_for(reply[:32]))

    def test_hazard_station_to_car(self):
        value=p.telemetry(role=2,synthetic=True,hazard=3)
        frame=self.station.seal(p.HAZARD,value,NOW)
        self.assertEqual(self.car.open(frame,NOW)['payload']['hazard'],3)

    def test_every_byte_tamper_rejected(self):
        frame=self.frame()
        for i in range(80):
            changed=bytearray(frame);changed[i]^=1
            with self.subTest(byte=i),self.assertRaises(ValueError):
                self.station.open(bytes(changed),NOW)
        # Failed packets must not poison replay state.
        self.station.open(frame,NOW)

    def test_replay_survives_restart(self):
        frame=self.frame();self.station.open(frame,NOW)
        self.b.close();self.b=State(Path(self.temp.name)/'b.sqlite')
        self.station.state=self.b
        with self.assertRaisesRegex(ValueError,'Replay'):self.station.open(frame,NOW)

    def test_transmit_sequence_survives_restart_and_key_id_change(self):
        first=self.frame()
        self.a.close();self.a=State(Path(self.temp.name)/'a.sqlite');self.car.state=self.a
        self.car.key_id=2
        second=self.frame()
        self.assertEqual(p.parse_header(second[:32])['sequence'],2)
        self.assertNotEqual(p.iv_for(first[:32]),p.iv_for(second[:32]))

    def test_old_new_and_out_of_order(self):
        first=self.frame();second=self.frame()
        with self.assertRaisesRegex(ValueError,'Stale'):self.station.open(second,NOW+5001)
        with self.assertRaisesRegex(ValueError,'Stale'):self.station.open(second,NOW-1001)
        self.station.open(second,NOW)
        with self.assertRaisesRegex(ValueError,'Replay'):self.station.open(first,NOW)

    def test_lengths_and_unknown_version(self):
        frame=self.frame()
        for malformed in (b'',frame[:-1],frame+b'0',frame[:4]+b'\x02'+frame[5:]):
            with self.assertRaises(ValueError):self.station.open(malformed,NOW)

    def test_wrong_identity_key(self):
        frame=self.frame()
        self.station.peer_id=3
        with self.assertRaises(ValueError):self.station.open(frame,NOW)
        self.station.peer_id=1;self.station.key=b'\xff'*16
        with self.assertRaises(ValueError):self.station.open(frame,NOW)

    def test_unavailable_and_range_rules(self):
        for fields in (dict(speed_cms=65535),dict(heading_cdeg=36000),dict(latitude_e7=0),dict(hazard=9)):
            with self.assertRaises(ValueError):p.telemetry(**fields)
        with self.assertRaises(ValueError):self.car.seal(p.HAZARD,p.telemetry(),NOW)

    def test_model_refused_by_default(self):
        strict=HpsClient(self.server.server_address[1])
        with self.assertRaisesRegex(ValueError,'FPGA required'):
            strict.encrypt(KEY,b'\x01'*12,b'a'*32,b'p'*32)

    def test_fragmented_serial_and_overflow_recovery(self):
        frame=self.frame();line=b'RX 841fe815b32c '+frame.hex().encode()+b'\n'
        decoder=LineDecoder();out=[]
        for byte in line:out.extend(decoder.feed(bytes([byte])))
        self.assertEqual(rx_line(out[0]),frame)
        self.assertEqual(tx_line(frame),b'TX '+frame.hex().encode()+b'\n')
        self.assertEqual(decoder.feed(b'x'*400+b'\nPING\n'),[b'PING'])

    def test_rpc_fragmentation_and_bounds(self):
        left,right=socket.socketpair()
        try:
            raw=b'{"version":1}';wire=struct.pack('!I',len(raw))+raw
            def send():
                for byte in wire:left.sendall(bytes([byte]))
            worker=threading.Thread(target=send);worker.start()
            self.assertEqual(read(right),dict(version=1));worker.join()
            left.sendall(struct.pack('!I',2049))
            with self.assertRaises(ValueError):read(right)
        finally:left.close();right.close()

    def test_missing_state_and_duplicate_initialization_fail(self):
        with self.assertRaises(ValueError):State(Path(self.temp.name)/'missing')
        with self.assertRaises(FileExistsError):State.initialize(Path(self.temp.name)/'a.sqlite')

    def test_concurrent_reservations_are_unique(self):
        path=self.a.path;results=[]
        def reserve():
            state=State(path)
            try:results.append(state.reserve(KEY,1))
            finally:state.close()
        workers=[threading.Thread(target=reserve) for _ in range(8)]
        for worker in workers:worker.start()
        for worker in workers:worker.join()
        self.assertEqual(sorted(results),list(range(1,9)))

    def test_sequence_exhaustion(self):
        scope=self.a.scope('tx',KEY,1)
        self.a.db.execute('INSERT INTO counters VALUES (?,?)',(scope,p.MAX_SEQUENCE));self.a.db.commit()
        with self.assertRaisesRegex(ValueError,'exhausted'):self.frame()


if __name__=='__main__':unittest.main(verbosity=2)
