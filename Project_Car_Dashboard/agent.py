"""Pi-side dashboard agent. JSON lines over SSH; Arduino and ESP have separate owners."""
import base64
import collections
import os
import json
import queue
import sys
import threading
import time
from pathlib import Path

OUTPUT_LOCK=threading.Lock()
def emit(event_type,**data):
    with OUTPUT_LOCK:
        print(json.dumps(dict(type=event_type,**data)),flush=True)


class Car:
    def __init__(self,port,clock_offset=0):
        import serial
        self.serial=serial.Serial(port,115200,timeout=.05,write_timeout=.2,exclusive=True)
        self.clock_offset=clock_offset;self.lock=threading.Lock();self.guarded=False;self.direction='stopped';self.pwm=0
        self.ranges={};self.steering=94;self.last_drive=0.;self.last_reply='';self.controller_ack=None
        deadline=time.monotonic()+3
        while time.monotonic()<deadline:
            line=self.serial.readline().decode(errors='replace').strip()
            if line:self.last_reply=line
            if 'DASHBOARD_WATCHDOG_V1' in line:self.guarded=True
        self.send('s')

    def send(self,command):
        self.serial.write((command+'\n').encode('ascii'))

    def stop(self):
        with self.lock:
            self.send('s');self.direction='stopped';self.pwm=0;self.last_drive=0

    def command(self,msg):
        action=msg['action']
        if action=='stop':self.stop();return
        with self.lock:
            if action=='drive':
                if not self.guarded:raise ValueError('Install dashboard watchdog firmware before driving')
                if abs(time.time()+getattr(self,'clock_offset',0)-msg.get('sent_at',0))>1:raise ValueError('Expired drive command; check clock synchronization')
                pwm=msg.get('pwm');angle=msg.get('steering');direction=msg.get('direction')
                if type(pwm)!=int or not 0<=pwm<=255 or type(angle)!=int or not 60<=angle<=130 or direction not in ('forward','reverse'):
                    raise ValueError('Invalid drive command')
                self.send('t '+str(angle));self.send(('f ' if direction=='forward' else 'b ')+str(pwm))
                self.direction=direction if pwm else 'stopped';self.pwm=pwm;self.steering=angle;self.last_drive=time.monotonic()
            elif action=='lights':
                self.send('lon' if msg.get('on') is True else 'loff')
            elif action=='steer':
                angle=msg.get('steering')
                if type(angle)!=int or not 60<=angle<=130:raise ValueError('Invalid steering')
                self.send('t '+str(angle));self.steering=angle
            else:raise ValueError('Unknown car action')

    def tick(self):
        if self.last_drive and time.monotonic()-self.last_drive>.45:self.stop()
        if self.serial.in_waiting:
            line=self.serial.readline().decode(errors='replace').strip()
            if line:
                self.last_reply=line
                parts=line.split()
                if len(parts)==3 and parts[0]=='RANGE':
                    try:
                        channel=int(parts[1]);distance=int(parts[2])
                        if 1<=channel<=5 and (distance==-1 or 2<=distance<=400):
                            self.ranges[channel]=dict(cm=None if distance==-1 else distance,at=time.monotonic())
                    except ValueError:pass
                if len(parts)==4 and parts[0]=='STATE':
                    try:
                        self.controller_ack=dict(direction=parts[1],pwm=int(parts[2]),steering=int(parts[3]),at=time.time())
                        self.direction=parts[1];self.pwm=int(parts[2]);self.steering=int(parts[3])
                    except ValueError:pass

    def state(self):
        return dict(ultrasonics={str(i):dict(cm=v['cm'] if time.monotonic()-v['at']<1.5 else None,fresh=time.monotonic()-v['at']<1.5) for i,v in self.ranges.items()},connected=True,guarded=self.guarded,direction=self.direction,pwm=self.pwm,
                    steering=self.steering,last_reply=self.last_reply,speed=None,controller_ack=self.controller_ack,
                    status='Commanded state; wheel speed is not measured')

    def close(self):
        try:self.stop()
        finally:self.serial.close()


def camera_worker(index,stop,autopilot=None):
    cap=None
    reader=None
    camera_stop=threading.Event()
    frames=queue.Queue(maxsize=1)
    try:
        import cv2
        from autonomy import detect_lane
        from sign_detector import SignWorker
        signs=SignWorker(autopilot.traffic,stop) if autopilot is not None else None
        cv2.setNumThreads(1)
        cap=cv2.VideoCapture(index)
        if not cap.isOpened():raise RuntimeError('Camera unavailable or already in use')
        cap.set(cv2.CAP_PROP_FOURCC,cv2.VideoWriter_fourcc(*'MJPG'))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH,640);cap.set(cv2.CAP_PROP_FRAME_HEIGHT,480)
        cap.set(cv2.CAP_PROP_FPS,30);cap.set(cv2.CAP_PROP_BUFFERSIZE,1)
        def capture():
            while not stop.is_set() and not camera_stop.is_set():
                ok,frame=cap.read()
                item=(time.monotonic(),frame if ok else None)
                try:frames.put_nowait(item)
                except queue.Full:
                    try:frames.get_nowait()
                    except queue.Empty:pass
                    try:frames.put_nowait(item)
                    except queue.Full:pass
                if not ok:return
        reader=threading.Thread(target=capture,daemon=True);reader.start()
        count=0;since=time.monotonic();fps=0.;dropped=0
        if autopilot is not None:autopilot.recent=collections.deque(maxlen=40)
        while not stop.is_set():
            started=time.monotonic()
            try:captured,frame=frames.get(timeout=.5)
            except queue.Empty:
                if autopilot is not None:autopilot.observe(dict(valid=False,reason='Camera stalled'))
                continue
            if frame is None:raise RuntimeError('Camera frame failed')
            if started-captured>.25:
                dropped+=1
                if autopilot is not None:autopilot.dropped_frames=dropped
                continue
            if autopilot is not None:
                raw=frame
                if signs:signs.submit(frame,captured)
                ignore=signs.recent_boxes() if signs else []
                sample=detect_lane(frame,ignore);sample['occluded']=bool(ignore);autopilot.observe(sample,now=captured)
                autopilot.recent.append((time.time(),raw,sample.get('overlay'),{k:v for k,v in sample.items() if k!='overlay'},autopilot.active))
                if sample.get('overlay') is not None:
                    frame=sample['overlay']
                    if signs:signs.draw(frame)
            count+=1;elapsed=time.monotonic()-since
            if elapsed>=1:
                fps=count/elapsed;count=0;since=time.monotonic()
                if autopilot is not None:autopilot.camera_fps=fps
            frame=cv2.resize(frame,(480,360),interpolation=cv2.INTER_AREA)
            ok,jpeg=cv2.imencode('.jpg',frame,[cv2.IMWRITE_JPEG_QUALITY,60])
            if ok:emit('camera',jpeg=base64.b64encode(jpeg.tobytes()).decode(),
                       captured_at=time.time(),fps=round(fps,1),
                       processing_ms=round((time.monotonic()-started)*1000,1))
            stop.wait(max(0,1/20-(time.monotonic()-started)))
    except Exception as error:
        if autopilot is not None:autopilot.observe(dict(valid=False,reason='Camera error'))
        emit('camera_error',error=str(error))
    finally:
        camera_stop.set()
        if reader:reader.join(timeout=1)
        if cap is not None:cap.release()


class SoftwareCrypto:
    # Explicit development backend; never presented as FPGA processing.
    def __init__(self):
        from python_model.aes_gcm import encrypt,decrypt
        self.enc,self.dec=encrypt,decrypt
    def encrypt(self,key,iv,aad,data):return self.enc(key,iv,data,aad)
    def decrypt(self,key,iv,aad,data,tag):return self.dec(key,iv,data,aad,tag)


def read_pi_health():
    """Pi CPU temperature (0.1 C) and throttle flags (low 4 bits of get_throttled), or None."""
    temp=throttled=None
    try:temp=int(round(int(open('/sys/class/thermal/thermal_zone0/temp').read())/100))
    except (OSError,ValueError):pass
    try:
        import subprocess
        out=subprocess.run(['vcgencmd','get_throttled'],capture_output=True,text=True,timeout=2).stdout
        throttled=int(out.strip().split('=')[1],16)&0xF
    except Exception:pass
    return temp,throttled


def car_status(car,autopilot,role=1):
    """What the car measures or decides, packed into the 32-byte STATUS message.
    Missing values stay 'not available'; nothing is invented (PWM is not a speed)."""
    from v2x.protocol import status_value
    f={}
    if car is not None:
        now=time.monotonic();near=None
        # Closest obstacle of the five ultrasonic sensors (1 left-front .. 5 rear), fresh readings only.
        for channel in range(1,6):
            r=car.ranges.get(channel)
            if r and now-r['at']<1.5 and r['cm'] is not None and (near is None or r['cm']<near[1]):near=(channel,int(r['cm']))
        if near:f['closest_sensor'],f['closest_cm']=near
        f['steering_deg']=max(0,min(180,int(car.steering)))
        f['pwm']=max(0,min(255,int(car.pwm)))
        f['direction']={'stopped':0,'forward':1,'reverse':2}.get(car.direction,0)
    if autopilot is not None:
        if autopilot.active:
            f['drive_mode']=6 if getattr(autopilot,'parking_since',None) is not None else 4 if autopilot.reverse_until is not None else 3 if autopilot.recovery_since is not None else 2 if autopilot.single_mode else 1
        elif autopilot.started_at is not None:f['drive_mode']=5
        fresh=time.monotonic()-autopilot.frame_at<.5
        f['camera_on']=1 if fresh else 0
        if fresh:
            f['lane_valid']=1 if autopilot.sample.get('valid') else 0
            lane=autopilot.sample.get('lane') or {}
            if lane.get('offset') is not None:f['lane_offset_milli']=max(-32767,min(32767,int(round(lane['offset']*1000))))
            if lane.get('heading_deg') is not None:f['lane_heading_ddeg']=max(-32767,min(32767,int(round(lane['heading_deg']*10))))
        traffic=getattr(autopilot,'traffic',None)
        if traffic is not None and traffic.at is not None and time.monotonic()-traffic.at<2:
            labels=set(traffic.labels)
            # Index of what is detected now: 0 none, 1 red, 2 yellow, 3 green, 4 stop, 5-8 speed 40/60/100/120, 9-17 other speeds, 18 bump, 19 parking.
            for code,label in ((1,'red_light'),(2,'yellow_light'),(3,'green_light'),(4,'stop_sign'),
                               (5,'speed limit 40'),(6,'speed limit 60'),(7,'speed limit 100'),(8,'speed limit 120'),
                               (9,'speed limit 10'),(10,'speed limit 20'),(11,'speed limit 30'),(12,'speed limit 50'),
                               (13,'speed limit 70'),(14,'speed limit 80'),(15,'speed limit 90'),(16,'speed limit 110'),
                               (17,'speed limit 130'),(18,'bump_sign'),(19,'parking_area')):
                if label in labels:f['sign']=code;break
    throttled=read_pi_health()[1]
    if throttled is not None:f['throttled']=throttled
    return status_value(role=role,**f)


def radio_worker(cfg,stop,requests,status_fn=None,on_station=None):
    """Radio/crypto never blocks the car watchdog loop."""
    radio=state=None
    try:
        from v2x.endpoint import Endpoint
        from v2x.state import State
        from v2x.rpc import HpsClient
        from v2x.radio import EspSerial
        from v2x.protocol import telemetry,encode_payload,RECEIPT,AWARENESS,HAZARD,STATUS,STATION,station_value
        from v2x.plaintext import PlainEndpoint
        insecure=cfg.get('communication_mode')=='plaintext'
        def endpoint(plain_mode):
            nonlocal state
            if state:state.close();state=None
            if plain_mode:return PlainEndpoint(cfg.get('node',1),cfg.get('peer',2))
            key=bytes.fromhex(Path(cfg['key_file']).expanduser().read_text().strip())
            state=State(Path(cfg['state_file']).expanduser())
            crypto=SoftwareCrypto() if cfg.get('software_crypto',False) else HpsClient(cfg.get('hps_port',8765),allow_model=cfg.get('allow_model',False))
            return Endpoint(cfg.get('node',1),cfg.get('peer',2),cfg.get('key_id',1),key,state,crypto)
        ep=endpoint(insecure)
        backend='UNENCRYPTED ESP-NOW' if insecure else ('PYTHON AES-GCM' if cfg.get('software_crypto') else 'DE10 FPGA AES-GCM')
        radio=EspSerial(cfg['esp_port'])
        emit('radio',connected=True,status=backend+' | '+cfg['esp_port'])
        pending={}
        # Station status: fixed location from config, operator settings from the dashboard.
        station_settings=dict(road_warning=0,zone_speed_pwm=0,traffic_light=0);verified=[0]
        if cfg.get('role','car')=='station':
            def station_status():
                f=dict(station_settings,fpga_ok=0 if insecure or cfg.get('software_crypto') else 1,verified_count=min(65535,verified[0]))
                loc=cfg.get('location') or {}
                if loc.get('latitude') is not None and loc.get('longitude') is not None:
                    f.update(latitude_e7=int(round(loc['latitude']*1e7)),longitude_e7=int(round(loc['longitude']*1e7)),
                             location_source=2,location_accuracy_m=int(loc.get('accuracy_m',65535)))
                return STATION,station_value(**f)
            periodic_message=station_status
        elif status_fn is not None:periodic_message=lambda:(STATUS,status_fn())
        else:periodic_message=lambda:(AWARENESS,telemetry(role=1 if cfg.get('role','car')=='car' else 2))
        def transmit(kind,value,ack=False):
            plain=encode_payload(value);frame=ep.seal(kind,value,timestamp_ms=int((time.time()+cfg.get('clock_offset_seconds',0))*1000));seq=int.from_bytes(frame[16:24],'big')
            radio.send(frame)
            if not ack:pending[seq]=time.monotonic()
            emit('packet',direction='tx',sequence=seq,kind=kind,plaintext=plain.hex(),decoded=value,
                 aad='' if insecure else frame[:32].hex(),ciphertext='' if insecure else frame[32:64].hex(),tag='' if insecure else frame[64:].hex(),
                 auth='Not authenticated' if insecure else 'Tag generated',delivery='Submitted to ESP; awaiting receipt' if not ack else 'Receipt submitted',
                 backend=backend,at=time.time())
        next_periodic=time.monotonic()+1
        interval=max(1.,float(cfg.get('periodic_seconds',2)))
        while not stop.is_set():
            if cfg.get('periodic',False) and time.monotonic()>=next_periodic:
                next_periodic=time.monotonic()+interval
                try:transmit(*periodic_message())
                except Exception as error:
                    if not insecure and not cfg.get('software_crypto'):emit('crypto_unavailable',error=str(error))
                    else:emit('error',error='Periodic message failed: '+str(error))
            try:
                msg=requests.get_nowait()
                if msg['action']=='radio_mode':
                    insecure=msg['mode']=='plaintext';ep=endpoint(insecure);pending.clear()
                    backend='UNENCRYPTED ESP-NOW' if insecure else ('PYTHON AES-GCM' if cfg.get('software_crypto') else 'DE10 FPGA AES-GCM')
                    emit('radio',connected=True,status=backend+' | '+cfg['esp_port'])
                elif msg['action']=='station_settings':
                    for k,limit in (('road_warning',4),('zone_speed_pwm',255),('traffic_light',3)):
                        v=msg.get(k)
                        if type(v) is int and 0<=v<=limit:station_settings[k]=v
                    emit('event',message='Station settings: '+', '.join('%s=%d'%kv for kv in station_settings.items()))
                elif msg['action']=='send':
                    value=telemetry(role=1 if cfg.get('role','car')=='car' else 2,
                                    **msg.get('measurements',{}))
                    transmit(HAZARD if value['hazard'] else AWARENESS,value)
            except queue.Empty:pass
            except Exception as error:emit('error',error='Send failed: '+str(error))
            frames,events=radio.poll()
            for event in events:
                if event:emit('event',message='ESP: '+event)
            for frame in frames:
                base=dict(direction='rx',sequence=int.from_bytes(frame[16:24],'big'),
                          ciphertext='' if insecure else frame[32:64].hex(),tag='' if insecure else frame[64:].hex(),aad='' if insecure else frame[:32].hex(),at=time.time(),
                          backend=backend)
                try:
                    message=ep.open(frame,clock_ms=int((time.time()+cfg.get('clock_offset_seconds',0))*1000));value=message['payload'];h=message['header']
                    if not insecure:
                        verified[0]+=1
                        # Only tag-verified station messages may change how the car drives.
                        if h['kind']==STATION and on_station is not None:on_station(value)
                    emit('packet',**base,kind=h['kind'],plaintext=encode_payload(value).hex(),decoded=value,
                         auth='Not authenticated' if insecure else 'Verified',delivery='Received without authentication' if insecure else 'Accepted')
                    if h['kind']==RECEIPT:
                        if value['reference_sender']==ep.node_id and value['reference_sequence'] in pending:
                            seq=value['reference_sequence'];del pending[seq]
                            emit('receipt',sequence=seq,authenticated=not insecure)
                    else:
                        transmit(RECEIPT,telemetry(role=1 if cfg.get('role','car')=='car' else 2,
                                  reference_sender=h['sender'],reference_sequence=h['sequence']),True)
                except ValueError as error:
                    emit('packet',**base,plaintext=None,decoded=None,auth='Rejected',delivery=str(error))
            for seq,start in list(pending.items()):
                if time.monotonic()-start>3:
                    del pending[seq];emit('receipt_timeout',sequence=seq)
    except Exception as error:emit('radio',connected=False,status=str(error))
    finally:
        if radio:radio.close()
        if state:state.close()


LOG_DIR=Path(__file__).resolve().parent/'logs'

def save_diagnostics(recent,event,events,dropped):
    """Persist the stop cause plus the last frames on the Pi for offline replay."""
    try:
        import cv2
        stamp=time.strftime('%Y%m%d_%H%M%S',time.localtime(event['wall']))+'_%03d'%int(event['wall']%1*1000)
        folder=LOG_DIR/('run_'+stamp+'_'+event['kind']);folder.mkdir(parents=True,exist_ok=True)
        meta=[]
        for i,(at,raw,overlay,sample,active) in enumerate(recent):
            cv2.imwrite(str(folder/('%02d_raw.jpg'%i)),raw,[cv2.IMWRITE_JPEG_QUALITY,85])
            if overlay is not None:cv2.imwrite(str(folder/('%02d_overlay.jpg'%i)),overlay,[cv2.IMWRITE_JPEG_QUALITY,70])
            meta.append(dict(index=i,wall=at,active=active,**sample))
        (folder/'frames.json').write_text(json.dumps(meta,default=str,indent=1))
        (folder/'event.json').write_text(json.dumps(dict(event,events=events,dropped_frames=dropped),default=str,indent=1))
    except Exception as error:
        emit('event',message='Autonomy diagnostic save failed: '+str(error))


def run(cfg):
    from autonomy import Autopilot
    from traffic import TrafficPolicy
    autopilot=Autopilot();autopilot.traffic=TrafficPolicy();LOG_DIR.mkdir(exist_ok=True);seen_events=0;clock_samples=[]
    stop=threading.Event();commands=queue.Queue(maxsize=32);radios=queue.Queue(maxsize=8);car=None
    def reader():
        try:
            for line in sys.stdin:
                if len(line)>4096:continue
                try:commands.put(json.loads(line),timeout=.1)
                except (ValueError,queue.Full):pass
        finally:stop.set()
    threading.Thread(target=reader,daemon=True).start()
    try:
        if cfg.get('role','car')=='car' and cfg.get('vehicle_enabled',True):
            try:car=Car(cfg.get('arduino_port','/dev/ttyACM0'),cfg.get('clock_offset_seconds',0))
            except Exception as error:emit('error',error='Arduino: '+str(error))
            if cfg.get('camera',True):
                def camera_keepalive(index=cfg.get('camera_index',0)):
                    # The USB camera can drop and re-enumerate (e.g. a voltage dip): reopen it instead of giving up.
                    while not stop.is_set():
                        camera_worker(index,stop,autopilot)
                        if not stop.wait(3):emit('event',message='Camera lost; reopening')
                threading.Thread(target=camera_keepalive,daemon=True).start()
        if cfg.get('radio_enabled',False):threading.Thread(target=radio_worker,args=(cfg,stop,radios,(lambda:car_status(car,autopilot)) if cfg.get('role','car')=='car' and cfg.get('vehicle_enabled',True) else None,(lambda v:autopilot.traffic.observe_station(v,time.monotonic())) if cfg.get('role','car')=='car' else None),daemon=True).start()
        else:emit('radio',connected=False,status='Configure key, state and HPS service to enable V2X')
        emit('ready',role=cfg.get('role','car'))
        previous=0
        while not stop.is_set():
            try:
                msg=commands.get(timeout=.03)
                if msg['action']=='disconnect':break
                elif msg['action'] in ('send','radio_mode','station_settings'):radios.put_nowait(msg)
                elif msg['action']=='snapshot':
                    # Diagnostics only: saves the recent raw frames; never touches motors.
                    try:snap=list(getattr(autopilot,'recent',[]))
                    except RuntimeError:snap=[]
                    threading.Thread(target=save_diagnostics,args=(snap,dict(kind='snapshot',reason=str(msg.get('label','manual'))[:40],wall=time.time()),list(autopilot.events),getattr(autopilot,'dropped_frames',0)),daemon=True).start()
                    emit('event',message='Snapshot of %d raw frames saved on Pi'%len(snap))
                elif msg['action']=='clock_sync':
                    # sent_at - now = true offset - pipe latency; the largest recent sample has the least latency.
                    sample=msg['sent_at']-time.time()
                    # The Pi's clock jumps when it syncs after boot: old samples are then wrong.
                    if clock_samples and abs(sample-max(clock_samples))>1:clock_samples.clear()
                    clock_samples.append(sample);del clock_samples[:-6]
                    offset=max(clock_samples)
                    if car:car.clock_offset=offset
                    emit('clock_sync',offset=round(offset,3),samples=len(clock_samples))
                elif car:
                    action=msg['action']
                    if action in ('auto_start','auto_heartbeat'):
                        skew=time.time()+car.clock_offset-msg.get('sent_at',0)
                        if abs(skew)>1:raise ValueError('Expired automatic control (laptop/Pi clock difference %.2f s)'%skew)
                        if action=='auto_start':autopilot.start(car,msg.get('pwm'))
                        else:
                            autopilot.heartbeat()
                            pwm=msg.get('pwm')
                            if type(pwm)==int and 1<=pwm<=150 and pwm!=autopilot.pwm:
                                autopilot.pwm=pwm      # operator changed the speed while driving
                                if autopilot.traffic is not None:autopilot.traffic.limit=None   # overrides the last speed sign until the next one
                    else:
                        if autopilot.active:autopilot.cancel(car,'Stopped: app sent '+action+(' ('+str(msg.get('reason'))+')' if msg.get('reason') else ''))
                        car.command(msg)
                else:raise ValueError('Car controller unavailable')
            except queue.Empty:pass
            except Exception as error:
                if car:
                    try:autopilot.cancel(car,'Stopped: command error: '+str(error))
                    except Exception:pass
                emit('error',error=str(error))
            try:
                if car:
                    autopilot.tick(car);car.tick()
            except Exception as error:
                if autopilot.active:autopilot.cancel_reason='Arduino link failed: '+str(error)
                emit('error',error='Arduino link failed: '+str(error));break
            if getattr(autopilot,'trace',None):
                rows,autopilot.trace=autopilot.trace,[]
                try:
                    with open(LOG_DIR/'drive_trace.jsonl','a') as log:
                        for row in rows:log.write(json.dumps(dict(row,run=autopilot.started_at))+'\n')
                except OSError:pass
            for event in [e for e in autopilot.events if e['seq']>seen_events]:
                seen_events=event['seq']
                event['ack']=car.controller_ack if car else None;event['arduino_last']=car.last_reply if car else None
                if event['kind'] in ('stop','pause'):
                    try:snapshot=list(getattr(autopilot,'recent',[]))
                    except RuntimeError:snapshot=[]
                    threading.Thread(target=save_diagnostics,args=(snapshot,dict(event),list(autopilot.events),getattr(autopilot,'dropped_frames',0)),daemon=True).start()
                try:
                    with open(LOG_DIR/'autonomy_events.jsonl','a') as log:log.write(json.dumps(event,default=str)+'\n')
                except OSError:pass
                emit('auto_event',**event)
            if time.monotonic()-previous>.25:
                previous=time.monotonic();emit('state',car=dict(car.state(),automatic=autopilot.state()) if car else dict(connected=False,direction='unavailable',pwm=0,guarded=False),at=time.time())
    finally:
        if autopilot.active:
            event=autopilot.record('stop',getattr(autopilot,'cancel_reason',None) or 'Agent stopped: app disconnected or SSH stdin closed')
            autopilot.active=False
            try:
                with open(LOG_DIR/'autonomy_events.jsonl','a') as log:log.write(json.dumps(event,default=str)+'\n')
                emit('auto_event',**event)
            except Exception:pass
        stop.set()
        if car:
            try:car.close()
            except Exception:pass


if __name__=='__main__':
    first=sys.stdin.readline(8192)
    run(json.loads(first))
