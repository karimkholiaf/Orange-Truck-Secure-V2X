"""Local dashboard server. Live controls run on Pi via a supervised SSH agent."""
import argparse
import atexit
import base64
from collections import deque
import json
import socket
import os
from pathlib import Path
import secrets
import shlex
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlparse
import webbrowser

# Never open a console window for child processes (ssh, scp, python), even when the
# server itself runs without a console.
if os.name == 'nt':
    _popen_init = subprocess.Popen.__init__
    def _hidden_popen(self, *args, **kwargs):
        kwargs['creationflags'] = kwargs.get('creationflags', 0) | getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        _popen_init(self, *args, **kwargs)
    subprocess.Popen.__init__ = _hidden_popen
from fpga_link import FpgaLink
from pairing import ensure_paired, pi_options

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'V2X_Communication'))
sys.path.insert(0,str(ROOT.parent/'AES_GCM'))


class Dashboard:
    def __init__(self,config):
        self.fpga_link=FpgaLink();self.communication_mode='secure';self.security_reason=''
        self.config=config;self.lock=threading.RLock();self.connection_lock=threading.Lock()
        self.station_process=None;self.station={};self.station_retry=0;self.process=None;self.mode='demo';self.phase='disconnected';self.error=''
        self.events=deque(maxlen=50);self.packets=deque(maxlen=100);self.packet_id=0
        self.car={};self.radio={};self.camera=None;self.camera_at=0;self.camera_fps=0;self.camera_error='Camera not connected'
        self.last_seen=0;self.last_drive=0;self.demo_key=secrets.token_bytes(16);self.demo_sequences={1:0,2:0}
        self.control_sequence=-1;self.closed=False;self.auto_reconnect=False;self.next_retry=0
        threading.Thread(target=self.monitor,daemon=True).start()

    def event(self,message):
        with self.lock:self.events.appendleft(dict(at=time.time(),message=message))

    def packet(self,values):
        with self.lock:
            self.packet_id+=1;values['id']=self.packet_id;self.packets.appendleft(values)

    def process_event(self,msg):
        kind=msg.get('type')
        with self.lock:
            self.last_seen=time.monotonic()
            if kind=='ready':
                self.phase='connected';self.error='';self.event('Pi service ready. Motors remain stopped.');self.next_clock_sync=0
                self.sync_clock()
            elif kind=='clock_sync':
                self.event('Laptop/Pi clock offset %.3f s (sync %s)'%(msg.get('offset',0),msg.get('samples')))
            elif kind=='state':self.car=msg['car']
            elif kind=='camera':
                self.camera=base64.b64decode(msg['jpeg'],validate=True);self.camera_at=time.monotonic();self.camera_error='';self.camera_fps=msg.get('fps',0)
            elif kind=='camera_error':self.camera_error=msg['error'];self.camera=None
            elif kind=='radio':self.radio=msg
            elif kind=='crypto_unavailable':self.use_plaintext(msg.get('error','FPGA service unavailable'))
            elif kind=='error':
                self.error=msg['error'];self.event(msg['error'])
                # A rejected 'expired' command means the Pi clock moved: measure it again now
                # (no reconnect needed); the next command then goes through.
                if 'Expired' in msg['error'] or 'clock difference' in msg['error']:self.next_clock_sync=0
            elif kind=='event':self.event(msg['message'])
            elif kind=='auto_event':
                self.event('Automatic %s: %s (lane %s, frame age %ss, lease age %ss, run %ss)'%(msg.get('kind'),msg.get('reason'),'valid' if msg.get('lane_valid') else 'invalid',msg.get('frame_age_s'),msg.get('lease_age_s'),msg.get('run_s')))
                try:
                    with open(ROOT/'results'/'autonomy_events.jsonl','a',encoding='utf-8') as log:log.write(json.dumps(dict(msg,laptop_wall=time.time()))+'\n')
                except OSError:pass
            elif kind=='packet':self.packet({k:v for k,v in msg.items() if k!='type'})
            elif kind in ('receipt','receipt_timeout'):
                for packet in self.packets:
                    if packet['direction']=='tx' and packet.get('sequence')==msg['sequence']:
                        packet['delivery']=('Authenticated receipt' if msg.get('authenticated',True) else 'Unverified receipt') if kind=='receipt' else 'Receipt timeout'

    def connect(self,mode,auto=False):
        if mode not in ('demo','live'):raise ValueError('Invalid mode')
        if not self.connection_lock.acquire(False):raise ValueError('Connection already changing')
        def work():
            # Automatic retries run quietly: keep the last message on screen instead of
            # flashing "Connecting..." every few seconds.
            quiet=auto and self.phase=='error';last_error=self.error
            try:
                self.disconnect()
                with self.lock:
                    self.mode=mode;self.phase='connecting';self.auto_reconnect=mode=='live';self.next_retry=time.monotonic()+10;self.error=last_error if quiet else '';self.packets.clear();self.car={};self.radio={};self.control_sequence=-1
                if mode=='demo':
                    with self.lock:
                        self.phase='connected';self.last_seen=time.monotonic()
                        self.car=dict(connected=True,guarded=True,direction='stopped',pwm=0,steering=94,speed=None)
                        self.radio=dict(connected=True,status='Simulated radio / software AES-GCM')
                        self.camera_error='Demo has no camera. Live video appears after Pi connection.'
                    self.event('Demo connected. No physical vehicle or radio is controlled.')
                    return
                cfg=self.config
                agent_config=dict(cfg['agent']);self.communication_mode='secure';self.security_reason=''
                if cfg.get('connection','ssh')=='local':
                    command=[sys.executable,'-u',str(ROOT/'agent.py')]
                    env=dict(os.environ,PYTHONPATH=os.pathsep.join([str(ROOT.parent/'V2X_Communication'),str(ROOT.parent/'AES_GCM')]))
                else:
                    ensure_paired(cfg, self.event)
                    host=cfg['ssh_host'];directory=cfg['remote_directory'];python=cfg['remote_python']
                    if host.startswith('-') or any(c.isspace() for c in host):raise ValueError('Invalid SSH host')
                    if not directory.startswith('/'):raise ValueError('Remote directory must be absolute')
                    options=['-o','BatchMode=yes','-o','ConnectTimeout=6','-o','ServerAliveInterval=2','-o','ServerAliveCountMax=2']+pi_options(cfg)
                    options+=self.pi_address_fallback(host)
                    self.event('Connecting SSH and installing the dashboard agent…')
                    commands=[['ssh']+options+[host,'mkdir -p '+shlex.quote(directory)],
                              ['scp','-q']+options+[str(ROOT/'agent.py'),str(ROOT/'autonomy.py'),str(ROOT/'traffic.py'),str(ROOT/'sign_detector.py'),str(ROOT/'phone_sign_reader.py'),host+':'+shlex.quote(directory+'/')],
                              ['scp','-q','-r']+options+[str(ROOT.parent/'V2X_Communication/v2x'),host+':'+shlex.quote(directory+'/')]]
                    commands.append(['scp','-q','-r']+options+[str(ROOT/'sign_models'),host+':'+shlex.quote(directory+'/')])
                    if cfg['agent'].get('software_crypto'):
                        commands.append(['scp','-q','-r']+options+[str(ROOT.parent/'AES_GCM/python_model'),host+':'+shlex.quote(directory+'/')])
                    for cmd in commands:
                        result=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
                        if result.returncode:raise RuntimeError(result.stderr.strip()[:500] or 'SSH deployment failed')
                    self.event('Checking sign-detection runtime on Pi…')
                    runtime=shlex.quote(python)+" -c 'import openvino, cv2'"
                    ready=subprocess.run(['ssh']+options+[host,runtime],capture_output=True,text=True,timeout=20)
                    if ready.returncode:
                        self.event('Installing OpenVINO for sign recognition…')
                        install=subprocess.run(['ssh']+options+[host,shlex.quote(python)+' -m pip install openvino==2026.4.1'],capture_output=True,text=True,timeout=240)
                        if install.returncode:raise RuntimeError('Sign runtime installation failed: '+install.stderr[-400:])
                    clock_start=time.time()
                    clock_result=subprocess.run(['ssh']+options+[host,shlex.quote(python)+" -c 'import time; print(time.time())'"],capture_output=True,text=True,timeout=10,check=True)
                    agent_config['clock_offset_seconds']=(clock_start+time.time())/2-float(clock_result.stdout.strip())
                    self.remember_pi_address(['ssh']+options+[host])
                    if cfg.get('fpga',{}).get('enabled'):
                        station_fpga=cfg['fpga'].get('used_by','car')=='station'
                        self.event('Checking laptop-to-FPGA connection for the station...' if station_fpga else 'Checking Pi-to-FPGA encrypted connection...')
                        try:
                            self.fpga_link.start(cfg)
                            self.event('Physical FPGA verified. Station crypto uses the DE10 FPGA; car crypto uses Python AES-GCM on the Pi.' if station_fpga
                                       else 'Physical FPGA verified. Car crypto uses hardware; station uses software.')
                        except Exception as failure:
                            self.fpga_link.stop();self.communication_mode='plaintext';self.security_reason=str(failure)
                            self.event('Connection not secure: FPGA unavailable. Car controls and unencrypted ESP telemetry remain available.')
                    agent_config['communication_mode']=self.communication_mode
                    remote='exec '+shlex.quote(python)+' -u '+shlex.quote(directory+'/agent.py')
                    command=['ssh']+options+[host,remote];env=None
                process=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                                         text=True,bufsize=1,env=env)
                with self.lock:self.process=process;self.last_seen=time.monotonic()
                process.stdin.write(json.dumps(agent_config)+'\n');process.stdin.flush()
                threading.Thread(target=self.read_agent,args=(process,),daemon=True).start()
                threading.Thread(target=self.read_errors,args=(process,),daemon=True).start()
                self.start_station()
            except Exception as error:
                self.fpga_link.stop()
                message=str(error)
                if any(k in message for k in ('Could not resolve hostname','timed out','Connection timed out','No route to host','Connection refused')):
                    message='Car (Raspberry Pi) not found on the network. Check the car is switched on and joined the hotspot.'
                with self.lock:self.phase='error';self.error=message
                self.event('Connection failed: '+str(error))
            finally:self.connection_lock.release()
        threading.Thread(target=work,daemon=True).start()

    LAST_PI_FILE=ROOT/'private'/'last_pi_address.txt'

    def pi_address_fallback(self,host):
        """If the Pi's name (e.g. uav.local) does not resolve, use the last address that worked."""
        try:
            name=next((l.split(None,1)[1] for l in subprocess.run(['ssh','-G',host],capture_output=True,text=True,timeout=5).stdout.splitlines()
                       if l.lower().startswith('hostname ')),host)
            socket.getaddrinfo(name,22)
            return []
        except Exception:
            try:
                ip=self.LAST_PI_FILE.read_text().strip()
                socket.inet_aton(ip)
                self.event('Car name not found; trying its last address '+ip)
                return ['-o','HostName='+ip,'-o','HostKeyAlias='+name]   # same saved host key as the name
            except Exception:
                return []

    def remember_pi_address(self,ssh_command):
        try:
            out=subprocess.run(ssh_command+["hostname -I"],capture_output=True,text=True,timeout=8).stdout.split()
            ip=next((a for a in out if a.count('.')==3),None)
            if ip:
                self.LAST_PI_FILE.parent.mkdir(exist_ok=True);self.LAST_PI_FILE.write_text(ip)
        except Exception:
            pass

    def restore_secure(self):
        """The DE10 tunnel dropped earlier: try it again and, if it works, switch both radios back to encrypted."""
        try:self.fpga_link.start(self.config)
        except Exception:return
        with self.lock:
            if self.communication_mode!='plaintext':return
            self.communication_mode='secure';self.security_reason=''
        try:self.send_agent(dict(action='radio_mode',mode='secure'))
        except Exception as failure:self.event('Radio mode switch failed: '+str(failure))
        if self.station_process:
            try:
                self.station_process.stdin.write(json.dumps(dict(action='radio_mode',mode='secure'))+chr(10));self.station_process.stdin.flush()
            except Exception as failure:self.event('Station mode switch failed: '+str(failure))
        self.event('FPGA available again: messages are encrypted again.')

    def use_plaintext(self,reason):
        if self.communication_mode=='plaintext':return
        self.communication_mode='plaintext';self.security_reason=reason
        self.fpga_link.stop()
        try:self.send_agent(dict(action='radio_mode',mode='plaintext'))
        except Exception as failure:self.event('Radio mode switch failed: '+str(failure))
        if self.station_process:
            try:
                self.station_process.stdin.write(json.dumps(dict(action='radio_mode',mode='plaintext'))+'\n');self.station_process.stdin.flush()
            except Exception as failure:self.event('Station mode switch failed: '+str(failure))
        self.event('Connection not secure: FPGA unavailable. ESP messages are now unencrypted.')

    def start_station(self):
        cfg=dict(self.config.get('station',{}));cfg['communication_mode']=self.communication_mode
        if not cfg.get('enabled'):return
        self.station_retry=time.monotonic()+10
        env=dict(os.environ,PYTHONPATH=os.pathsep.join([str(ROOT.parent/'V2X_Communication'),str(ROOT.parent/'AES_GCM')]))
        process=subprocess.Popen([sys.executable,'-u',str(ROOT/'agent.py')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1,env=env)
        self.station_process=process
        process.stdin.write(json.dumps(cfg)+'\n');process.stdin.flush()
        def read():
            try:
                for line in process.stdout:
                    if process is not self.station_process:return
                    msg=json.loads(line);kind=msg.get('type')
                    with self.lock:
                        if kind=='radio':self.station=dict(msg,log=self.station.get('log',[]))
                        elif kind=='packet':
                            self.station['last_'+msg['direction']]=dict(sequence=msg['sequence'],auth=msg['auth'],at=msg['at'])
                            # Per-message station results, so the UI can show what the station did with each frame.
                            log=self.station.setdefault('log',[])
                            log.append({k:msg.get(k) for k in ('direction','sequence','kind','auth','delivery','plaintext','ciphertext','tag','decoded','backend','at')})
                            del log[:-60]
                        elif kind=='error':self.event('Station: '+msg['error'])
            finally:
                if process is self.station_process:self.station=dict(connected=False,status='Station disconnected; retrying')
        threading.Thread(target=read,daemon=True).start()
        threading.Thread(target=lambda:list(process.stderr),daemon=True).start()

    def stop_station(self):
        process=self.station_process;self.station_process=None;self.station={}
        if process:
            try:
                process.stdin.write('{"action":"disconnect"}\n');process.stdin.flush();process.stdin.close();process.wait(timeout=3)
            except Exception:
                process.terminate();process.wait(timeout=3)

    def read_agent(self,process):
        try:
            for line in process.stdout:
                if process is not self.process:return
                try:self.process_event(json.loads(line))
                except (ValueError,KeyError):self.event('Invalid agent response')
        finally:
            if process is self.process:
                with self.lock:
                    self.phase='error';self.error='Pi connection closed';self.car={};self.camera=None
                self.event('Pi connection closed. Reconnect to restore service.')

    def read_errors(self,process):
        for line in process.stderr:
            if process is self.process and line.strip():self.event(line.strip()[:300])

    def sync_clock(self):
        # Offset measured over the open agent pipe (ms latency), not a fresh SSH login.
        try:self.send_agent(dict(action='clock_sync',sent_at=time.time()))
        except Exception as error:self.event('Clock sync failed: '+str(error))
        self.next_clock_sync=time.monotonic()+15

    def send_agent(self,msg):
        process=self.process
        if not process or process.poll() is not None:raise ValueError('Pi agent is disconnected')
        process.stdin.write(json.dumps(msg)+'\n');process.stdin.flush()

    def disconnect(self):
        with self.lock:
            self.auto_reconnect=False;self.phase="disconnected"
        self.stop_station()
        with self.lock:
            process=self.process;self.process=None
            self.auto_reconnect=False;self.phase='disconnected';self.car={};self.camera=None;self.camera_at=0;self.last_drive=0
            self.radio={};self.camera_error='Camera not connected'
        if process:
            try:
                process.stdin.write('{"action":"disconnect"}\n');process.stdin.flush();process.stdin.close()
                process.wait(timeout=3)
            except Exception:
                process.terminate()
                try:process.wait(timeout=2)
                except subprocess.TimeoutExpired:process.kill()

        self.fpga_link.stop()

    def action(self,msg):
        action=msg.get('action')
        if action not in ('stop','drive','lights','steer','send','station_send','station_settings','tamper','auto_start','auto_heartbeat','snapshot'):raise ValueError('Unknown action')
        with self.lock:
            if self.phase!='connected':raise ValueError('Connect first')
            if action in ('drive','stop','auto_start','auto_heartbeat'):
                sequence=msg.get('control_sequence')
                if type(sequence)!=int:raise ValueError('Missing control sequence')
                if sequence<=self.control_sequence and action in ('drive','auto_start','auto_heartbeat'):return
                self.control_sequence=max(self.control_sequence,sequence)
            if action in ('auto_start','auto_heartbeat') and self.mode!='live':raise ValueError('Automatic requires live camera and Arduino')
            if action=='auto_start' and (type(msg.get('pwm'))!=int or not 1<=msg['pwm']<=150):raise ValueError('Automatic output must be 1-150 PWM')
            if action=='drive':
                if type(msg.get('pwm'))!=int or not 0<=msg['pwm']<=255 or type(msg.get('steering'))!=int or not 60<=msg['steering']<=130 or msg.get('direction') not in ('forward','reverse'):
                    raise ValueError('Invalid drive values')
                if not self.car.get('guarded'):raise ValueError('Watchdog firmware required')
                self.last_drive=time.monotonic()
            if action=='steer' and (type(msg.get('steering'))!=int or not 60<=msg['steering']<=130):raise ValueError('Invalid steering')
            if self.mode=='live':
                if action=='tamper':raise ValueError('Tamper test is available in demo only')
                if action=='station_settings':
                    if not self.station_process:raise ValueError('Station not running')
                    self.station_process.stdin.write(json.dumps(dict(action='station_settings',**{k:msg.get(k) for k in ('road_warning','zone_speed_pwm','traffic_light')}))+chr(10));self.station_process.stdin.flush();return
                if action=='station_send':
                    if not self.station.get('connected') or not self.station_process:raise ValueError('Station ESP disconnected')
                    self.station_process.stdin.write(json.dumps(dict(action='send',measurements=msg.get('measurements',{})))+'\n');self.station_process.stdin.flush();return
                msg=dict(msg,sent_at=time.time());self.send_agent(msg);return
            if action=='drive':self.car.update(direction=msg['direction'],pwm=msg['pwm'],steering=msg['steering'])
            elif action=='stop':self.car.update(direction='stopped',pwm=0);self.last_drive=0
            elif action=='steer':self.car['steering']=msg['steering']
            elif action=='lights':self.car['lights']=msg.get('on') is True
            elif action in ('send','tamper'):self.demo_packet(action=='tamper',msg.get('measurements',{}))

    def demo_packet(self,tamper=False,measurements=None):
        from v2x.protocol import telemetry,encode_payload,header,iv_for,now_ms
        from python_model.aes_gcm import encrypt,decrypt
        value=telemetry(synthetic=True,**(measurements or {}))
        plain=encode_payload(value);self.demo_sequences[1]+=1;seq=self.demo_sequences[1]
        aad=header(2 if value['hazard'] else 1,1,1,2,seq,now_ms())
        cipher,tag=encrypt(self.demo_key,iv_for(aad),plain,aad)
        assert decrypt(self.demo_key,iv_for(aad),cipher,aad,tag)==plain
        self.packet(dict(direction='tx',sequence=seq,kind=2 if value['hazard'] else 1,plaintext=plain.hex(),decoded=value,
                    ciphertext=cipher.hex(),tag=tag.hex(),aad=aad.hex(),auth='Tag generated',
                    delivery='Simulated peer verified',backend='SOFTWARE DEMO',at=time.time()))
        reply=telemetry(role=2,synthetic=True,hazard=3);raw=encode_payload(reply)
        self.demo_sequences[2]+=1;rseq=self.demo_sequences[2]
        rh=header(2,1,2,1,rseq,now_ms());rc,rt=encrypt(self.demo_key,iv_for(rh),raw,rh)
        if tamper:rt=bytes([rt[0]^1])+rt[1:]
        recovered=decrypt(self.demo_key,iv_for(rh),rc,rh,rt)
        self.packet(dict(direction='rx',sequence=rseq,kind=2,plaintext=recovered.hex() if recovered else None,
                    decoded=reply if recovered else None,ciphertext=rc.hex(),tag=rt.hex(),aad=rh.hex(),
                    auth='Verified' if recovered else 'Rejected',delivery='Simulated incoming station warning',
                    backend='SOFTWARE DEMO',at=time.time()))

    def monitor(self):
        while not self.closed:
            time.sleep(.1)
            if self.closed:return
            with self.lock:
                if self.phase=='connected' and self.mode=='demo' and self.last_drive and time.monotonic()-self.last_drive>.45:
                    self.car.update(direction='stopped',pwm=0);self.last_drive=0
                if self.phase=='connected' and self.mode=='live' and time.monotonic()-self.last_seen>2:
                    self.phase='error';self.error='Pi heartbeat lost';self.car={};self.camera=None
                if self.phase=='connected' and self.mode=='live' and self.communication_mode=='secure' and self.config.get('fpga',{}).get('enabled') and not self.fpga_link.alive():
                    self.use_plaintext('FPGA link lost')
                if self.phase=='connected' and self.mode=='live' and time.monotonic()>=getattr(self,'next_clock_sync',1e18):self.sync_clock()
                fpga_retry=(self.phase=='connected' and self.mode=='live' and self.communication_mode=='plaintext'
                            and self.config.get('fpga',{}).get('enabled') and time.monotonic()>=getattr(self,'next_fpga_retry',0))
                if fpga_retry:self.next_fpga_retry=time.monotonic()+30
                retry=self.auto_reconnect and self.phase=='error' and time.monotonic()>=self.next_retry
            if fpga_retry and not self.closed:
                threading.Thread(target=self.restore_secure,daemon=True).start()
            if self.phase=='connected' and self.mode=='live' and self.config.get('station',{}).get('enabled') and not self.station.get('connected') and time.monotonic()>self.station_retry:
                with self.connection_lock:
                    if self.phase=='connected':
                        self.stop_station();self.start_station()
            if retry and not self.closed:
                try:self.connect('live',auto=True)
                except ValueError:pass

    def snapshot(self):
        with self.lock:
            return dict(communication_mode=self.communication_mode,security_reason=self.security_reason,auto_reconnect=self.auto_reconnect,mode=self.mode,phase=self.phase,error=self.error,car=dict(self.car),radio=dict(self.radio),station=dict(self.station),
                        packets=list(self.packets),events=list(self.events),camera_available=self.camera is not None and time.monotonic()-self.camera_at<2,
                        camera_fps=self.camera_fps,camera_error=self.camera_error,host=self.config.get('ssh_host','local') if self.config.get('connection')!='local' else 'Local device agent',role=self.config['agent'].get('role','car'))

    def close(self):self.closed=True;self.disconnect()


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def reply(self,status,data,content_type='application/json'):
        raw=json.dumps(data).encode() if content_type=='application/json' else data
        self.send_response(status);self.send_header('Content-Type',content_type)
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
    def do_GET(self):
        path=urlparse(self.path).path
        if path=='/api/state':self.reply(200,self.server.dashboard.snapshot())
        elif path=='/api/token':self.reply(200,dict(token=self.server.token))
        elif path=='/camera.jpg':
            d=self.server.dashboard
            if d.camera is not None and time.monotonic()-d.camera_at<2:self.reply(200,d.camera,'image/jpeg')
            else:self.reply(404,dict(error='No fresh camera frame'))
        elif path in ('/','/style.css','/app.js','/car-logo.png'):
            name='index.html' if path=='/' else path[1:]
            types={'index.html':'text/html; charset=utf-8','style.css':'text/css','app.js':'text/javascript','car-logo.png':'image/png'}
            self.reply(200,(ROOT/'web'/name).read_bytes(),types[name])
        else:self.reply(404,dict(error='Not found'))
    def do_POST(self):
        # Only a locally opened dashboard with its random token may control hardware.
        if self.headers.get('X-Dashboard-Token')!=self.server.token:
            self.reply(403,dict(error='Invalid dashboard token'));return
        origin=self.headers.get('Origin')
        if origin and origin!='http://127.0.0.1:'+str(self.server.server_port):
            self.reply(403,dict(error='Invalid origin'));return
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=4096:raise ValueError('Invalid request size')
            msg=json.loads(self.rfile.read(size));path=urlparse(self.path).path
            if path=='/api/start':
                dashboard=self.server.dashboard
                if dashboard.phase not in ('connected','connecting'):
                    dashboard.connect(dashboard.config.get('startup_mode','live'),auto=True)
            elif path=='/api/connect':self.server.dashboard.connect(msg['mode'],auto=msg.get('auto',False))
            elif path=='/api/disconnect':self.server.dashboard.disconnect()
            elif path=='/api/preview':
                from v2x.protocol import telemetry,encode_payload
                value=telemetry(synthetic=msg.get('mode')=='demo',**msg.get('measurements',{}))
                self.reply(200,dict(hex=encode_payload(value).hex(),decoded=value));return
            elif path=='/api/action':self.server.dashboard.action(msg)
            else:raise ValueError('Unknown endpoint')
            self.reply(200,dict(ok=True))
        except Exception as error:self.reply(400,dict(error=str(error)))


def make_server(port=8088,config=None):
    cfg=config or json.loads((ROOT/('config.json' if (ROOT/'config.json').exists() else 'config.example.json')).read_text())
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    server.token=secrets.token_urlsafe(32);server.dashboard=Dashboard(cfg)
    return server


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8088);p.add_argument('--no-browser',action='store_true')
    args=p.parse_args();server=make_server(args.port);atexit.register(server.dashboard.close)
    url='http://127.0.0.1:'+str(server.server_port)
    print('Project Car dashboard: '+url,flush=True)
    if not args.no_browser:webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.dashboard.close();server.server_close()
