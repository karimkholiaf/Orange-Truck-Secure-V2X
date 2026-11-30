import json
from pathlib import Path
import threading
import time
import unittest
from urllib.request import Request,urlopen
from urllib.error import HTTPError
import server

ROOT=Path(__file__).resolve().parent


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.server=server.make_server(0)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.base='http://127.0.0.1:'+str(self.server.server_port)
        self.token=json.load(urlopen(self.base+'/api/token'))['token']
    def tearDown(self):
        self.server.dashboard.close();self.server.shutdown();self.server.server_close();self.thread.join()
    def post(self,path,body,token=True):
        request=Request(self.base+path,data=json.dumps(body).encode(),headers={'Content-Type':'application/json',**({'X-Dashboard-Token':self.token} if token else {})})
        return json.load(urlopen(request))
    def connect(self):
        self.post('/api/connect',{'mode':'demo'})
        for _ in range(30):
            if self.server.dashboard.phase=='connected':return
            time.sleep(.05)
        self.fail('Connection timeout')
    def test_csrf_and_disconnected_control(self):
        with self.assertRaises(HTTPError) as error:self.post('/api/connect',{'mode':'demo'},False)
        self.assertEqual(error.exception.code,403)
        with self.assertRaises(HTTPError):self.post('/api/action',{'action':'drive'})
    def test_drive_timeout_and_stop_order(self):
        self.connect()
        self.post('/api/action',dict(action='drive',direction='forward',pwm=50,steering=94,control_sequence=1))
        self.assertEqual(self.server.dashboard.car['pwm'],50)
        self.post('/api/action',dict(action='stop',control_sequence=3))
        self.post('/api/action',dict(action='drive',direction='forward',pwm=50,steering=94,control_sequence=2))
        self.assertEqual(self.server.dashboard.car['pwm'],0)
        self.post('/api/action',dict(action='drive',direction='reverse',pwm=30,steering=94,control_sequence=4))
        time.sleep(.7)
        self.assertEqual(self.server.dashboard.car['pwm'],0)
    def test_plaintext_preview_crypto_and_rejection(self):
        preview=self.post('/api/preview',dict(mode='demo',measurements={'speed_cms':125}))
        self.assertEqual(len(preview['hex']),64)
        self.connect();self.post('/api/action',dict(action='send',measurements={'speed_cms':125}))
        packets=self.server.dashboard.snapshot()['packets']
        self.assertEqual(len(packets),2)
        self.assertEqual(packets[0]['auth'],'Verified')
        self.assertEqual(packets[1]['plaintext'],preview['hex'])
        self.post('/api/action',dict(action='tamper'))
        rejected=self.server.dashboard.snapshot()['packets'][0]
        self.assertEqual(rejected['auth'],'Rejected');self.assertIsNone(rejected['plaintext'])
    def test_disconnect_and_reconnect_stops(self):
        self.connect();self.post('/api/action',dict(action='drive',direction='forward',pwm=50,steering=94,control_sequence=1))
        self.post('/api/disconnect',{});self.assertEqual(self.server.dashboard.phase,'disconnected')
        self.connect();self.assertEqual(self.server.dashboard.car['pwm'],0)
    def test_live_agent_local_handshake_and_disconnect(self):
        self.server.dashboard.config=dict(connection='local',agent=dict(role='station',radio_enabled=False,camera=False))
        self.post('/api/connect',dict(mode='live'))
        for _ in range(80):
            if self.server.dashboard.phase=='connected':break
            time.sleep(.05)
        self.assertEqual(self.server.dashboard.phase,'connected',self.server.dashboard.error)
        process=self.server.dashboard.process
        self.post('/api/disconnect',{})
        self.assertIsNotNone(process.poll())

    def test_app_start_connects_once_and_disconnect_cancels_retry(self):
        self.server.dashboard.config=dict(connection='local',startup_mode='live',agent=dict(role='station',radio_enabled=False,camera=False))
        self.post('/api/start',{})
        for _ in range(80):
            if self.server.dashboard.phase=='connected':break
            time.sleep(.05)
        self.assertEqual(self.server.dashboard.phase,'connected')
        self.assertTrue(self.server.dashboard.auto_reconnect)
        process=self.server.dashboard.process
        self.post('/api/start',{})
        self.assertIs(self.server.dashboard.process,process)
        self.post('/api/disconnect',{})
        self.assertFalse(self.server.dashboard.auto_reconnect)

    def test_arduino_guard_and_expired_motion(self):
        import agent
        class Serial:
            in_waiting=0
            def __init__(self):self.sent=[]
            def write(self,value):self.sent.append(value)
        car=agent.Car.__new__(agent.Car)
        car.serial=Serial();car.lock=threading.Lock();car.guarded=False
        car.direction='stopped';car.pwm=0;car.last_drive=0;car.steering=94
        command=dict(action='drive',direction='forward',pwm=50,steering=94,sent_at=time.time())
        with self.assertRaisesRegex(ValueError,'watchdog'):car.command(command)
        self.assertEqual(car.serial.sent,[])
        car.guarded=True;command['sent_at']=time.time()-2
        with self.assertRaisesRegex(ValueError,'Expired'):car.command(command)
        command['sent_at']=time.time();car.command(command)
        self.assertIn(b'f 50\n',car.serial.sent)
        car.last_drive=time.monotonic()-1;car.tick()
        self.assertEqual(car.serial.sent[-1],b's\n');self.assertEqual(car.pwm,0)

    def test_packet_event_and_software_backend(self):
        import agent,io,contextlib,tempfile
        from v2x.endpoint import Endpoint
        from v2x.state import State
        from v2x.protocol import telemetry
        out=io.StringIO()
        with contextlib.redirect_stdout(out):agent.emit('packet',kind=1)
        self.assertEqual(json.loads(out.getvalue()),dict(type='packet',kind=1))
        with tempfile.TemporaryDirectory() as directory:
            a=State.initialize(Path(directory)/'a.sqlite');b=State.initialize(Path(directory)/'b.sqlite')
            try:
                tx=Endpoint(1,2,1,bytes(range(16)),a,agent.SoftwareCrypto())
                rx=Endpoint(2,1,1,bytes(range(16)),b,agent.SoftwareCrypto())
                frame=tx.seal(1,telemetry(),timestamp_ms=10000)
                self.assertEqual(rx.open(frame,clock_ms=10001)['header']['sender'],1)
                with self.assertRaisesRegex(ValueError,'Replay'):rx.open(frame,clock_ms=10002)
            finally:a.close();b.close()

    def test_invalid_values_and_no_camera(self):
        self.connect()
        with self.assertRaises(HTTPError):self.post('/api/action',dict(action='drive',direction='forward',pwm=999,steering=94,control_sequence=1))
        with self.assertRaises(HTTPError) as error:urlopen(self.base+'/camera.jpg')
        self.assertEqual(error.exception.code,404)


def browser_test():
    from playwright.sync_api import sync_playwright
    srv=server.make_server(0);thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
    output=ROOT/'images';output.mkdir(exist_ok=True)
    errors=[]
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',headless=True)
            page=browser.new_page(viewport={'width':1600,'height':1150},device_scale_factor=1)
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto('http://127.0.0.1:'+str(srv.server_port));page.locator('#connect').click()
            page.wait_for_function("document.querySelector('#connectionLabel').textContent==='Demo connected'")
            page.locator('#speed').fill('125');page.locator('#heading').fill('9000');page.locator('#obstacle').fill('250')
            page.locator('#send').click();page.wait_for_function("document.querySelector('#rxAuth').textContent==='Verified'")
            page.screenshot(path=str(output/'dashboard_desktop.png'),full_page=True)
            page.locator('.driving-grid').screenshot(path=str(output/'vehicle_controls.png'))
            page.locator('#communications').screenshot(path=str(output/'secure_messages.png'))
            box=page.locator('#forward').bounding_box();page.mouse.move(box['x']+40,box['y']+15);page.mouse.down();page.wait_for_timeout(350)
            self_state=srv.dashboard.snapshot();assert self_state['car']['direction']=='forward',self_state
            page.mouse.up();page.wait_for_timeout(600);assert srv.dashboard.car['pwm']==0
            page.locator('#automaticDriveMode').click();page.wait_for_timeout(200)
            assert page.locator('#forward').is_disabled()
            assert page.locator('#lights').count()==0
            page.keyboard.down('w');page.wait_for_timeout(200);page.keyboard.up('w');assert srv.dashboard.car['pwm']==0
            page.locator('.control-panel').screenshot(path=str(output/'automatic_mode_demo.png'))
            page.locator('#manualDriveMode').click();page.wait_for_timeout(200);assert page.locator('#forward').is_enabled()
            page.locator('#tamper').click();page.wait_for_function("document.querySelector('#rxAuth').textContent==='Rejected'")
            assert 'WITHHELD' in page.locator('#rxPlain').inner_text()
            page.locator('#communications').screenshot(path=str(output/'rejected_packet.png'))
            page.locator('#reconnect').click();page.wait_for_timeout(800);assert srv.dashboard.car['pwm']==0
            page.set_viewport_size({'width':390,'height':844});page.wait_for_timeout(300)
            assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth'), 'Mobile overflow'
            page.screenshot(path=str(output/'dashboard_mobile.png'),full_page=True)
            assert not errors,errors
            browser.close()
    finally:srv.dashboard.close();srv.shutdown();srv.server_close();thread.join()
    print('PASS: browser connect, message preview/encryption, verified RX, hold/release, rejection, reconnect, mobile layout; no JS errors.')


if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(DashboardTests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():raise SystemExit(1)
    browser_test()
