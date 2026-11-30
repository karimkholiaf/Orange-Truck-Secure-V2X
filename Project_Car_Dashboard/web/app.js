const $=id=>document.getElementById(id);
let drivingMode='manual',autoTimer=null,autoBusy=false;
let token='',selectedMode='demo',snapshot={},driveTimer=null,driveDirection=null,driveBusy=false,selectedPacket=null,controlSequence=Date.now();
const hex=value=>value?value.match(/.{1,8}/g).join(' '):'—';
const time=value=>new Date(value*1000).toLocaleTimeString([],{hour12:false});
function shortError(m){if(!m)return m;if(/not found on the network/i.test(m))return 'Car not found on network';if(/server not running/i.test(m))return 'Dashboard server not running';return m.length>70?m.slice(0,67)+'…':m}
function error(message){$('error').textContent=shortError(message);$('error').title=message||'';$('error').classList.toggle('hidden',!message)}
async function api(path,body,retried){const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json','X-Dashboard-Token':token},body:JSON.stringify(body)});const v=await r.json();
 // After a dashboard restart the old token is invalid: fetch the new one once and retry.
 if(r.status===403&&!retried&&/token/i.test(v.error||'')){token=(await(await fetch('/api/token')).json()).token;return api(path,body,true)}
 if(!r.ok)throw Error(v.error||'Request failed');return v}
async function act(body){if(['drive','stop','auto_start','auto_heartbeat'].includes(body.action)){controlSequence=Math.max(Date.now(),controlSequence+1);body.control_sequence=controlSequence;}try{return await api('/api/action',body)}catch(e){error(e.message);throw e}}
function measurements(){const value={};for(const [id,key] of [['speed','speed_cms'],['heading','heading_cdeg'],['obstacle','obstacle_cm']]){if($(id).value!==''){if(!$(id).checkValidity())throw Error('Check '+id+' value');value[key]=Number($(id).value)}}return value}
async function preview(){try{const v=await api('/api/preview',{mode:selectedMode,measurements:measurements()});$('preview').textContent=hex(v.hex);$('previewNote').textContent=(selectedMode==='demo'?'Simulated preview data. ':'')+'Missing sensors remain unavailable. No key is displayed.'}catch(e){error(e.message)}}
function selectMode(mode){selectedMode=mode;$('demoMode').classList.toggle('selected',mode==='demo');$('liveMode').classList.toggle('selected',mode==='live');$('modeBadge').textContent=mode==='demo'?'SOFTWARE PREVIEW':'LIVE DEVICES';$('notice').textContent=mode==='demo'?'Offline preview runs locally. It does not operate a real vehicle, camera or ESP32.':'Connect starts the Pi dashboard service via SSH. Motors stay stopped until you hold a drive control.';preview()}
$('demoMode').onclick=()=>selectMode('demo');$('liveMode').onclick=()=>selectMode('live');
async function connect(){stopDrive();error('');try{await api('/api/connect',{mode:selectedMode,auto:selectedMode==='live'})}catch(e){error(e.message)}}
$('connect').onclick=connect;$('reconnect').onclick=connect;
$('disconnect').onclick=async()=>{stopDrive();try{await api('/api/disconnect',{})}catch(e){error(e.message)}};
async function drive(){if(driveBusy||!driveDirection)return;driveBusy=true;try{await act({action:'drive',direction:driveDirection,pwm:Number($('pwm').value),steering:Number($('steering').value)})}catch{stopDrive()}finally{driveBusy=false}}
function startDrive(direction){if(drivingMode!=='manual'||snapshot.phase!=='connected'||!snapshot.car?.guarded)return;stopDrive(false);driveDirection=direction;$(direction==='forward'?'forward':'reverse').classList.add('held');drive();driveTimer=setInterval(drive,150)}
function stopDrive(send=true,reason='Stop pressed'){if(autoTimer)clearInterval(autoTimer);autoTimer=null;if(driveTimer)clearInterval(driveTimer);driveTimer=null;driveDirection=null;$('forward').classList.remove('held');$('reverse').classList.remove('held');if(send&&snapshot.phase==='connected')act({action:'stop',reason}).catch(()=>{})}
for(const [id,direction] of [['forward','forward'],['reverse','reverse']]){const b=$(id);b.onpointerdown=e=>{if(e.button!==0)return;e.preventDefault();b.setPointerCapture(e.pointerId);startDrive(direction)};b.onpointerup=()=>stopDrive();b.onpointercancel=()=>stopDrive();b.onlostpointercapture=()=>{if(driveDirection===direction)stopDrive()}}
$('stop').onclick=()=>stopDrive(true,'Stop button');window.addEventListener('blur',()=>stopDrive(true,'browser window lost focus'));document.addEventListener('visibilitychange',()=>{if(document.hidden)stopDrive(true,'browser tab hidden')});
window.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();stopDrive();releaseSteer();return}if(/INPUT|TEXTAREA|SELECT/.test(e.target.tagName)||e.repeat)return;if(['w','a','s','d'].includes(e.key.toLowerCase()))e.preventDefault();if(e.key.toLowerCase()==='a')startSteer('left');if(e.key.toLowerCase()==='d')startSteer('right');if(e.key.toLowerCase()==='w')startDrive('forward');if(e.key.toLowerCase()==='s')startDrive('reverse')});window.addEventListener('keyup',e=>{if(['w','s'].includes(e.key.toLowerCase()))stopDrive();if(['a','d'].includes(e.key.toLowerCase()))releaseSteer()});
$('pwm').oninput=()=>{$('pwmValue').textContent=$('pwm').value+' PWM'};
$('steering').oninput=()=>{$('steeringValue').textContent=$('steering').value+'°'};
$('steering').onchange=()=>{if(snapshot.phase==='connected')act({action:'steer',steering:Number($('steering').value)}).catch(()=>{})};
$('center').onclick=()=>{$('steering').value=94;$('steeringValue').textContent='94°';$('steering').onchange()};
async function chooseDrivingMode(mode){
 stopDrive(false);
 if(snapshot.phase==='connected'){
  try{await act({action:'stop'})}catch{return}
 }
 drivingMode=mode;
 for(const [id,value] of [['manualDriveMode','manual'],['automaticDriveMode','automatic']]){
  $(id).classList.toggle('mode-active',value===mode);$(id).setAttribute('aria-pressed',String(value===mode));
 }
 $('drivingModeHelp').textContent=mode==='manual'?'Manual selected. Hold a direction to drive.':'Automatic selected. Place the car on a clear marked track, set PWM (1–150), then press Start automatic.';
 $('operationMode').textContent=mode==='manual'?'Manual operation':'Automatic — not running';
 $('leaseStatus').textContent=mode==='manual'?'Hold-to-drive':'Lane following';$('automaticPanel').classList.toggle('hidden',mode!=='automatic');document.querySelector('.control-panel').classList.toggle('is-automatic',mode==='automatic');releaseSteer();
 if(snapshot.car)render(snapshot);
}
$('manualDriveMode').onclick=()=>chooseDrivingMode('manual');
$('automaticDriveMode').onclick=()=>chooseDrivingMode('automatic');
$('startAutomatic').onclick=async()=>{
 if($('startAutomatic').classList.contains('running')){stopDrive(true,'Stop button');return}
 error('');const pwm=Number($('pwm').value);
 if(pwm<1||pwm>150){error('Choose motor output between 1 and 150 PWM for Automatic.');return}
 try{
  await act({action:'auto_start',pwm});
  if(autoTimer)clearInterval(autoTimer);
  autoTimer=setInterval(async()=>{if(autoBusy)return;autoBusy=true;try{await act({action:'auto_heartbeat',pwm:Number($('pwm').value)})}catch(e){stopDrive(true,'heartbeat request failed: '+(e&&e.message||e))}finally{autoBusy=false}},200);
 }catch{}
};
for(const id of ['speed','heading','obstacle'])$(id).oninput=preview;
$('send').onclick=async()=>{error('');try{await act({action:'send',measurements:measurements()});selectedPacket=null}catch(e){error(e.message)}};
$('stationSend').onclick=()=>act({action:'station_send'}).catch(()=>{});
$('tamper').onclick=async()=>{try{await act({action:'tamper'});selectedPacket=null}catch{}};
function badge(id,text,kind=''){const el=$(id);el.textContent=text;el.className='badge '+kind}
const KINDS={1:'Awareness',2:'Hazard warning',3:'Receipt',4:'Car status',5:'Station status'};
const DIRS=['stopped','forward','reverse'],MODES=['manual','following lane','following one boundary','paused','backing up','automatic stopped','parking'],
 SIGNS=['none','red light','yellow light','green light','stop sign','speed 40','speed 60','speed 100','speed 120','speed 10','speed 20','speed 30','speed 50','speed 70','speed 80','speed 90','speed 110','speed 130','bump','parking'],
 SENSORS=['none','left-front','left-rear','right-front','right-rear','rear'];
const LOC_SOURCES=['not available','laptop location service','fixed (entered)'],ROAD_WARNINGS=['none','road works','accident','obstacle on road','slippery road'],LIGHTS=['none','red','yellow','green'];
function stationRows(d){const cap=t=>t[0].toUpperCase()+t.slice(1),code=(word,n)=>cap(word)+' ('+n+')';
 return [['Location',d.latitude_e7===-2147483648?null:(d.latitude_e7/1e7).toFixed(6)+', '+(d.longitude_e7/1e7).toFixed(6)],
  ['Location source',code(LOC_SOURCES[d.location_source]||'?',d.location_source)],
  ['Accuracy',d.location_accuracy_m===65535?null:'± '+d.location_accuracy_m+' m'],
  ['Road warning',code(ROAD_WARNINGS[d.road_warning]||'?',d.road_warning)],
  ['Zone speed limit',d.zone_speed_pwm?d.zone_speed_pwm+' PWM':'None (0)'],
  ['Traffic light',code(LIGHTS[d.traffic_light]||'?',d.traffic_light)],
  ['DE10 FPGA',code(d.fpga_ok?'OK':'off',d.fpga_ok)],
  ['Car messages verified',String(d.verified_count)]]}
function statusRows(d){const cap=t=>t[0].toUpperCase()+t.slice(1),code=(word,n)=>cap(word)+' ('+n+')';
 return [['Closest obstacle',d.closest_cm===65535?null:d.closest_cm+' cm · '+code(SENSORS[d.closest_sensor],d.closest_sensor)],
  ['Steering',d.steering_deg===255?null:d.steering_deg+'° (94 = straight)'],
  ['Motor',d.pwm+' PWM · '+code(DIRS[d.direction]||'?',d.direction)],['Driving',code(MODES[d.drive_mode]||'?',d.drive_mode)],
  ['Lane',d.lane_valid===255?null:code(d.lane_valid?'found':'not found',d.lane_valid)],
  ['Lane offset',d.lane_offset_milli===-32768?null:(d.lane_offset_milli/1000).toFixed(3)+' lane widths'],
  ['Lane angle',d.lane_heading_ddeg===-32768?null:(d.lane_heading_ddeg/10).toFixed(1)+'°'],
  ['Sign / light',code(SIGNS[d.sign]||'?',d.sign)],
  ['Pi power',d.throttled===255?null:code(d.throttled?'warning':'OK',d.throttled)],
  ['Camera',code(d.camera_on?'on':'off',d.camera_on)]]}
function field(v,missing,fmt){return v===missing?null:fmt(v)}
function readable(d){if(!d)return [];
 const items=[['Speed',field(d.speed_cms,65535,v=>v+' cm/s')],['Heading',field(d.heading_cdeg,65535,v=>(v/100).toFixed(2)+'°')],
  ['Obstacle',field(d.obstacle_cm,65535,v=>v+' cm')],['Acceleration',field(d.acceleration_cms2,-32768,v=>v+' cm/s²')],
  ['Position',d.latitude_e7===-2147483648?null:(d.latitude_e7/1e7).toFixed(6)+', '+(d.longitude_e7/1e7).toFixed(6)],
  ['Hazard',d.hazard?'Level '+d.hazard:'None']];
 return items}
function cryptoOf(status){return (status||'').split(' | ')[0]||'—'}
function nice(name){return name==='PYTHON AES-GCM'?'Python AES-GCM':name==='DE10 FPGA AES-GCM'?'DE10 FPGA':name==='UNENCRYPTED ESP-NOW'?'No encryption':name}
function setStep(id,state,text){const li=$(id);li.className=state;if(text)li.textContent=text}
function summary(p){const d=p.decoded||{};if(p.kind===5){const r=stationRows(d),g=k=>(r.find(x=>x[0]===k)||[])[1];return 'Station status: '+(g('Location')?'at '+g('Location'):'no location')+', road warning '+g('Road warning')+', light '+g('Traffic light')}if(p.kind===4){const r=statusRows(d),g=k=>(r.find(x=>x[0]===k)||[])[1];return 'Car status: '+g('Motor')+', steering '+(g('Steering')||'n/a').split(' ')[0]+', '+g('Driving')+(g('Closest obstacle')?', closest '+g('Closest obstacle'):'')+(d.sign?', sees '+SIGNS[d.sign]:'')}if(p.kind===3)return 'Receipt: "I received your message #'+d.reference_sequence+' and it is genuine"';
 const parts=readable(d).filter(([k,v])=>v!=null&&k!=='Hazard').map(([k,v])=>k+' '+v);if(d.hazard)parts.unshift('HAZARD level '+d.hazard);
 return (parts.length?parts.join(', '):'No sensor values available')+(d.hazard?'':' · no hazard')}
function sides(p){return p.direction==='tx'?['car','station']:['station','car']}
function cap(w){return w[0].toUpperCase()+w.slice(1)}
function verdict(p){// what the receiver did with this message
 if(p.backend==='UNENCRYPTED ESP-NOW')return 'plain';
 if(p.direction==='rx')return p.auth==='Verified'?'ok':p.auth==='Rejected'?'bad':'wait';
 const e=(snapshot.station?.log||[]).find(x=>x.direction==='rx'&&x.sequence===p.sequence);
 return e?(e.auth==='Verified'?'ok':e.auth==='Rejected'?'bad':'wait'):(/Authenticated receipt/.test(p.delivery)?'ok':'wait')}
function cryptoNames(){const car=nice(cryptoOf(snapshot.radio?.status)),st=nice(cryptoOf(snapshot.station?.status));return {car,station:st}}
let timelineOpen=new Set(),lastSeenId=0,animQueue=[],animating=false;
function setState(side,text,cls){const el=$(side==='car'?'carState':'stationState');el.textContent=text;el.className='state '+(cls||'');$(side==='car'?'pCar':'pStation').className='party '+(cls||'')}
function animate(){if(animating||!animQueue.length)return;animating=true;
 if(animQueue.length>3)animQueue=animQueue.slice(-2);   // stay close to real time
 const p=animQueue.shift(),[from,to]=sides(p),names=cryptoNames(),plain=p.backend==='UNENCRYPTED ESP-NOW',kind=p.kind===3?'Receipt':(KINDS[p.kind]||'Message');
 const ltr=from==='car',dot=$('nowDot'),fast=animQueue.length?0.6:1;
 $('nowTitle').textContent=cap(from)+' → '+cap(to)+' · '+kind+' #'+p.sequence;
 $('nowPlain').textContent=summary(p);$('nowArrow').className='arrowhead '+(ltr?'right':'left');
 dot.style.transition='none';dot.style.left=ltr?'0%':'100%';dot.className='dot';
 setState(from,plain?'Preparing (no encryption)':'Encrypting with '+names[from],'busy');setState(to,'Listening','');
 $('nowSub').textContent=plain?'Sent without encryption':cap(from)+' encrypts the plaintext and adds an authentication tag';
 setTimeout(()=>{setState(from,'Sending','busy');setState(to,'Receiving','busy');$('nowSub').textContent='Travelling over ESP-NOW radio';
  requestAnimationFrame(()=>{dot.style.transition='left '+(0.55*fast)+'s ease-in-out';dot.style.left=ltr?'100%':'0%'})},380*fast);
 setTimeout(()=>{setState(from,'Sent','');setState(to,plain?'Reading (no check possible)':'Verifying with '+names[to],'busy');$('nowSub').textContent=plain?'Received as plaintext':cap(to)+' checks the tag, then decrypts'},1000*fast);
 setTimeout(()=>{const v=verdict(p);dot.className='dot '+(v==='ok'?'ok':v==='bad'?'bad':'');
  setState(to,v==='ok'?'Verified ✓':v==='bad'?'Rejected ✕':v==='plain'?'Received (unverified)':'Verifying…',v==='ok'?'good':v==='bad'?'fail':'');
  $('nowSub').textContent=v==='ok'?cap(to)+' verified the message — it is genuine and unchanged':v==='bad'?cap(to)+' rejected the message':v==='plain'?'No encryption: cannot be verified':'Waiting for '+to+' result';
  setTimeout(()=>{setState(from,'Idle','');animating=false;animate()},350*fast)},1400*fast)}
function latest(list,dir){return list.filter(p=>p.direction===dir&&p.kind!==3).sort((a,b)=>b.sequence-a.sequence)[0]}
function words(id,p){const el=$(id);el.replaceChildren();
 if(!p||(p.kind!==4&&p.kind!==5)||!p.decoded){el.className='words';el.textContent=p?(p.plaintext?summary(p):'—'):'—';return}
 el.className='words status-grid';for(const [k,v] of (p.kind===5?stationRows(p.decoded):statusRows(p.decoded))){const a=document.createElement('span'),b=document.createElement('b');a.textContent=k;b.textContent=v??'not available';if(v==null)b.className='na';el.append(a,b)}}
function fillSide(side,rx,tx,peer){
 const names=cryptoNames(),mine=side==='car'?names.car:names.station,theirs=side==='car'?names.station:names.car,plain=x=>x&&x.backend==='UNENCRYPTED ESP-NOW';
 const set=(id,v)=>{$(side+id).textContent=v};
 if(tx){words(side+'TxWords',tx);set('TxPlain',hex(tx.plaintext));
  set('TxCipher',plain(tx)?'— not encrypted (encryption unavailable)':hex(tx.ciphertext));
  set('TxTag',plain(tx)?'— no tag (encryption unavailable)':hex(tx.tag));
  set('TxMeta',(KINDS[tx.kind]||'Message')+' #'+tx.sequence+' · '+time(tx.at)+' · '+(plain(tx)?'sent without encryption':'encrypted with '+mine))}
 else{words(side+'TxWords',null);for(const k of ['TxPlain','TxCipher','TxTag'])set(k,'—');set('TxMeta','Nothing sent yet')}
 const v=$(side+'Verdict');
 if(rx){const ok=rx.auth==='Verified',bad=rx.auth==='Rejected';
  set('RxCipher',plain(rx)?'— not encrypted (sent as plaintext)':hex(rx.ciphertext));
  set('RxTag',plain(rx)?'— no tag received':hex(rx.tag));
  v.textContent=plain(rx)?'No tag to compare (unencrypted)':ok?'Match ✓ — computed tag equals received tag, message is genuine':bad?'Mismatch ✕ — message rejected':rx.auth||'—';
  v.className='verdict '+(ok?'good':bad?'bad':'');
  if(rx.plaintext)words(side+'RxWords',rx);else set('RxWords',bad?'Not decrypted — tag mismatch, plaintext withheld':'—');set('RxPlain',rx.plaintext?hex(rx.plaintext):'—');
  set('RxMeta',(KINDS[rx.kind]||'Message')+' #'+rx.sequence+' · '+time(rx.at)+' · '+(plain(rx)?'received without encryption':'checked and decrypted with '+mine))}
 else{words(side+'RxWords',null);for(const k of ['RxCipher','RxTag','RxPlain'])set(k,'—');v.textContent='—';v.className='verdict';set('RxMeta','Nothing received yet')}}
function renderSplit(packets){
 const names=cryptoNames();$('carSideCrypto').textContent='Pi · '+names.car;$('stationSideCrypto').textContent='Laptop · '+names.station;
 fillSide('car',latest(packets,'rx'),latest(packets,'tx'),'Station');
 const log=(snapshot.station?.log||[]);fillSide('station',latest(log,'rx'),latest(log,'tx'),'Car')}
function showAad(p){$('decoded').textContent=p?JSON.stringify(p.decoded,null,2):'No message selected.';
 $('aad').textContent=(p?.backend==='UNENCRYPTED ESP-NOW'?'No authenticated header (plaintext mode)':'AAD (authenticated header):\n'+(p?hex(p.aad):'—'))}
function renderPackets(packets){
 const names=cryptoNames();$('carCryptoLbl').textContent='Pi · '+names.car;$('stationCryptoLbl').textContent='Laptop · '+names.station;
 const fresh=packets.filter(p=>p.id>lastSeenId).sort((a,b)=>a.id-b.id);
 if(fresh.length){if(lastSeenId===0)animQueue.push(fresh[fresh.length-1]);else animQueue.push(...fresh);lastSeenId=fresh[fresh.length-1].id;animate()}
 if(!packets.length){lastSeenId=0;$('nowTitle').textContent='Waiting for messages';$('nowPlain').textContent='';setState('car','Idle');setState('station','Idle')}
 renderSplit(packets);
 const chosen=packets.find(p=>p.id===selectedPacket)||packets[0];showAad(chosen);
 $('backendLabel').textContent=snapshot.phase==='connected'?'Car: '+names.car+' · Station: '+names.station:'No cryptographic backend connected';
 $('txCount').textContent=packets.filter(p=>p.direction==='tx').length;$('rxCount').textContent=packets.filter(p=>p.direction==='rx').length;
 const down=packets.find(p=>p.direction==='rx'&&p.kind!==3);
 $('authSummary').textContent=down?'Latest from station: '+down.auth:'No authentication results yet';
 const tbody=$('history');tbody.replaceChildren();if(!packets.length){const tr=document.createElement('tr'),td=document.createElement('td');td.colSpan=5;td.className='empty-row';td.innerHTML='<div class="empty-state"><span>⇄</span><strong>No messages yet</strong><small>They appear here once the car and the station are connected.</small></div>';tr.append(td);tbody.append(tr)}
 for(const p of packets.slice(0,30)){const tr=document.createElement('tr');tr.dataset.id=p.id;for(const [i,text] of [time(p.at),(p.direction==='tx'?'Car → Station':'Station → Car')+(p.kind===3?' (receipt)':''),p.sequence,p.auth,p.delivery].entries()){const td=document.createElement('td');td.textContent=text;if(i===4){const t=String(text||'').toLowerCase();td.className=/reject|fail|invalid|tamper/.test(t)?'result-bad':/ok|verif|deliver|accept|receipt/.test(t)?'result-good':''}tr.append(td)}tr.onclick=()=>{selectedPacket=p.id;renderPackets(snapshot.packets)};tbody.append(tr)}}
// Activity: plain wording, repeated lines grouped with a counter, technical detail on hover.
function friendlyEvent(m){m=m.replace(/demo/gi,'preview');
 const rules=[[/ssh: connect to host .* Connection timed out/i,'Car not reachable (connection timed out)'],
  [/Could not resolve hostname|Name or service not known/i,'Car not found on the network'],
  [/Car name not found; trying its last address (\S+)/i,'Car name not found, trying its last address $1'],
  [/Connecting SSH and installing the dashboard agent.*/i,'Connecting to the car…'],
  [/Host key verification failed/i,'Car identity check failed (SSH host key)'],
  [/Connection refused/i,'Car refused the connection (service not running)'],
  [/Laptop\/Pi clock offset (-?[\d.]+) s.*/i,'Clock synchronised (offset $1 s)'],
  [/^ESP: QUEUED$/i,'Radio message queued']];
 for(const [re,txt] of rules)if(re.test(m))return m.replace(re,txt).replace(/^Connection failed: /,'');
 return m}
let lastEventAt=0;
function renderEvents(events){const box=$('events');box.replaceChildren();const groups=[];
 for(const e of events){const text=friendlyEvent(e.message);const g=groups[groups.length-1];
  if(g&&g.text===text){g.count++;continue}
  if(groups.length>=12)break;groups.push({text,raw:e.message,at:e.at,count:1})}
 // A repeating cycle (A,B,C,A,B,C…) collapses too: keep the first of each text, count the rest.
 const seen=new Map();const out=[];
 for(const g of groups){if(seen.has(g.text)){seen.get(g.text).count+=g.count;continue}seen.set(g.text,g);out.push(g)}
 if(!out.length){const p=document.createElement('p');p.className='muted';p.textContent='Ready when you are.';box.append(p)}
 for(const g of out){const div=document.createElement('div');div.className='event';div.title=g.raw;const t=document.createElement('time');t.textContent=time(g.at);
  const span=document.createElement('span');span.textContent=g.text;div.append(t,span);
  if(g.count>1){const c=document.createElement('b');c.className='event-count';c.textContent='×'+g.count;div.append(c)}box.append(div)}
 const newest=events[0]?.at||0;const live=$('activityLive');
 if(live&&newest>lastEventAt&&lastEventAt){live.classList.remove('pulse');void live.offsetWidth;live.classList.add('pulse')}
 lastEventAt=Math.max(lastEventAt,newest)}
function safe(fn){try{fn()}catch(e){console.error(e);showPageWarning(e)}}
function render(s){snapshot=s;if(['connected','connecting','error'].includes(s.phase)&&selectedMode!==s.mode)selectMode(s.mode);const connected=s.phase==='connected',changing=s.phase==='connecting';$('connectionLabel').textContent=changing?(s.error?'Waiting for car':'Connecting…'):connected?(s.mode==='demo'?'Preview connected':'Device connected'):s.phase==='error'?'Connection interrupted':'Vehicle disconnected';$('connectionDot').classList.toggle('on',connected);$('hostLabel').textContent=s.mode==='demo'?'Offline preview · no physical hardware':s.host+' · SSH agent';$('connect').disabled=connected||changing;$('connect').classList.toggle('busy',changing&&!connected);$('connect').hidden=connected;$('connect').textContent=changing?'Connecting…':'Connect';$('reconnect').disabled=changing;$('disconnect').disabled=!connected||changing;$('disconnect').hidden=!connected;$('demoMode').disabled=connected||changing;$('liveMode').disabled=connected||changing;
 renderSensors(s.car||{});
 const automatic=s.car.automatic||{};{const running=!!automatic.active;const b=$('startAutomatic');
 b.disabled=!running&&(!connected||s.mode!=='live'||!automatic.lane_valid);b.classList.toggle('running',running);
 const lbl=document.querySelector('.auto-power-label');if(lbl)lbl.textContent=running?'Running · click to stop':'Stopped · click to start';
 b.title=b.ariaLabel=running?'Stop automatic':'Start automatic'}$('automaticStatus').textContent=automatic.active?automatic.status:automatic.status?(automatic.status+' · '+(automatic.lane_valid?'Lane ready':(automatic.reason||'Waiting for both lane boundaries'))):'Waiting for live camera';const traffic=automatic.traffic||{};if(traffic.reason)$('automaticStatus').textContent+=' · '+traffic.reason;else if(traffic.speed_limit)$('automaticStatus').textContent+=' · Sign '+traffic.speed_limit+' · PWM cap '+traffic.pwm_cap;if(traffic.yellow)$('automaticStatus').textContent+=' · Yellow: slow';if(traffic.hold)$('startAutomatic').disabled=true;if(drivingMode==='automatic')$('operationMode').textContent=automatic.active?((automatic.status.startsWith('Paused')||traffic.hold)?'Automatic paused':'Automatic running'):'Automatic stopped';
 for(const id of ['forward','reverse'])$(id).disabled=drivingMode!=='manual'||!connected||!s.car.guarded;
 for(const id of ['steering','center','left','right'])$(id).disabled=drivingMode!=='manual'||!connected||!s.car.connected;
 const insecure=s.mode==='live'&&s.communication_mode==='plaintext';$('insecureNotice').hidden=!insecure;$('cryptoModeBadge').textContent=insecure?'ENCRYPTION LOCKED':'AES-128-GCM · 80 BYTES';$('send').textContent=insecure?'Send from car (unencrypted) ↗':'Send from car ↗';
 $('stationSend').disabled=!connected||s.mode!=='live'||!s.station?.connected;$('send').disabled=!connected||!s.radio.connected;$('tamper').disabled=!connected||s.mode!=='demo';
 $('vehicleState').textContent=!connected?'Offline':s.car.direction==='forward'?'Forward requested':s.car.direction==='reverse'?'Reverse requested':s.car.connected?'Stopped command':'Unavailable';$('stateDetail').textContent=connected?(s.mode==='demo'?'Simulated vehicle state':(s.car.controller_ack?'Arduino acknowledged · no wheel feedback':'Commanded state · no wheel feedback')):'Awaiting connection';$('actualPwm').textContent=s.car.pwm||0;$('motionLabel').textContent=connected?(s.car.direction||'No controller'):'Stationary / disconnected';document.querySelector('.vehicle-schematic').classList.toggle('moving',!!s.car.pwm);badge('guardBadge',s.car.guarded?'DRIVE LEASE READY':'DRIVE DISABLED',s.car.guarded?'good':'');$('secureLink').textContent=s.radio.connected?(s.mode==='demo'?'Simulation':insecure?'Not secure · ESP connected':'ESP connected'):'Not connected';$('radioDetail').textContent='Car: '+(s.radio.status||'ESP32')+' | Station: '+(s.station?.connected?(s.station.status||'connected'):s.station?.status||'offline');
 const video=s.camera_available&&connected;$('cameraImage').classList.toggle('hidden',!video);$('cameraEmpty').classList.toggle('hidden',video);badge('cameraBadge',video?'LIVE':'NO SIGNAL',video?'good':'');$('cameraReason').textContent=(s.camera_error||'Camera unavailable').replace(/demo/gi,'Preview');$('cameraSource').textContent=video?('Raspberry Pi camera | '+(s.camera_fps||0)+' FPS'):'No video source';if(video){$('cameraTime').textContent=new Date().toLocaleTimeString()}else{$('cameraImage').removeAttribute('src');$('cameraTime').textContent='—'}
 if(s.error)error(s.error);if(!connected&&driveDirection)stopDrive(false);safe(()=>renderPackets(s.packets));safe(()=>renderEvents(s.events||[])) }
let serverDown=false;
async function poll(){let s=null;
 try{const r=await fetch('/api/state',{cache:'no-store'});if(!r.ok)throw Error();s=await r.json()}
 catch{stopDrive(false);if(!serverDown){serverDown=true}
  try{render({...snapshot,phase:'error',error:'Dashboard server not running. Starting it again from the desktop shortcut fixes this; the page reconnects by itself.',car:{},radio:{},camera_available:false,packets:snapshot.packets||[],events:snapshot.events||[]})}catch(e){console.error(e)}
  setTimeout(poll,1000);return}
 // Server back after a restart: take the new token.
 if(serverDown){serverDown=false;try{token=(await(await fetch('/api/token')).json()).token}catch{}}
 // A bug in one part of the page must not look like a dead server or stop the updates.
 try{render(s);$('pageWarning')?.remove()}catch(e){console.error('display error',e);showPageWarning(e)}
 setTimeout(poll,400)}
function showPageWarning(e){if($('pageWarning'))return;const d=document.createElement('div');d.id='pageWarning';d.style.cssText='position:fixed;bottom:12px;right:12px;z-index:99;background:#fff7ed;border:1px solid #fdba74;color:#9a3412;padding:8px 12px;border-radius:10px;font:13px Arial';d.textContent='Display problem in one panel ('+e.message+'). Connection and controls are fine.';document.body.append(d)}
(async()=>{try{token=(await(await fetch('/api/token')).json()).token;await preview();poll()}catch(e){error(e.message)}})();setInterval(()=>{$('clock').textContent=new Date().toLocaleTimeString([],{hour12:false})},1000);

// Independent video refresh; never overlap image requests or wait for state polling.
let cameraBusy=false;
function refreshCamera(){
 if(snapshot.phase==='connected'&&snapshot.camera_available&&!document.hidden&&!cameraBusy){
  cameraBusy=true;const img=$('cameraImage');
  const done=()=>{cameraBusy=false;setTimeout(refreshCamera,50)};
  img.onload=done;img.onerror=done;img.src='/camera.jpg?t='+Date.now();
 }else setTimeout(refreshCamera,100);
}
refreshCamera();

let steeringHeld=null;
function startSteer(side){
 if(drivingMode!=='manual'||snapshot.phase!=='connected'||!snapshot.car?.connected)return;
 steeringHeld=side;for(const id of ['left','right'])$(id).classList.toggle('held',id===side);
 $('steering').value=side==='left'?118:70;$('steering').oninput();$('steering').onchange();
}
function releaseSteer(){
 if(!steeringHeld)return;steeringHeld=null;
 for(const id of ['left','right'])$(id).classList.remove('held');
 $('steering').value=94;$('steering').oninput();
 if(snapshot.phase==='connected'&&drivingMode==='manual')$('steering').onchange();
}
for(const side of ['left','right']){
 const button=$(side);button.onpointerdown=e=>{if(e.button!==0)return;e.preventDefault();button.setPointerCapture(e.pointerId);startSteer(side)};
 button.onpointerup=releaseSteer;button.onpointercancel=releaseSteer;button.onlostpointercapture=releaseSteer;
}
window.addEventListener('blur',releaseSteer);
document.addEventListener('visibilitychange',()=>{if(document.hidden)releaseSteer()});
$('stop').addEventListener('click',releaseSteer);
const navLinks=[...document.querySelectorAll('.rail-item')];
function highlightNav(id){for(const a of navLinks){const active=a.hash==='#'+id;a.classList.toggle('active',active);if(active)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current')}}
let navLockUntil=0;
for(const a of navLinks)a.addEventListener('click',()=>{navLockUntil=Date.now()+900;highlightNav(a.hash.slice(1))});
window.addEventListener('scroll',()=>{if(Date.now()<navLockUntil)return;let id='overview';for(const section of ['communications','activity'])if($(section).getBoundingClientRect().top<innerHeight*.45)id=section;highlightNav(id)},{passive:true});

// Sensor positions are user-mapped, never guessed from electrical channel order.
// New five-sensor wiring replaces the earlier experimental position mapping.
const sensorMapKey='orangeTruckSensorMapAllFiveV2';
let sensorMapping={left_front:'1',left_rear:'2',right_front:'3',right_rear:'4',rear:'5'};
try{const saved=JSON.parse(localStorage.getItem(sensorMapKey)||'null');if(saved&&typeof saved==='object'&&!Array.isArray(saved))sensorMapping=saved}catch{}
for(const select of document.querySelectorAll('[data-sensor-position]')){
 select.disabled=false;
 select.value=sensorMapping[select.dataset.sensorPosition]||'';
 select.addEventListener('change',()=>{
  const pos=select.dataset.sensorPosition,value=select.value;
  for(const key of Object.keys(sensorMapping)){if(key!==pos&&sensorMapping[key]===value)delete sensorMapping[key]}
  sensorMapping[pos]=value;localStorage.setItem(sensorMapKey,JSON.stringify(sensorMapping));
  for(const other of document.querySelectorAll('[data-sensor-position]'))other.value=sensorMapping[other.dataset.sensorPosition]||'';
  renderSensors(snapshot.car||{});
 });
}
function renderSensors(car){
 const readings=car.ultrasonics||{};
 const container=$('sensorChannels');container.replaceChildren();
 for(let i=1;i<=5;i++){
  const value=readings[i];const cm=value?.fresh&&Number.isFinite(value.cm)?value.cm:null;
  const el=document.createElement('span');el.className='channel-value';el.textContent='CH '+i+': '+(cm===null?'No reading':cm+' cm');container.append(el);
 }
 for(const pos of ['left_front','left_rear','right_front','right_rear','rear']){
  const value=readings[sensorMapping[pos]];const cm=car.connected&&value?.fresh&&Number.isFinite(value.cm)?value.cm:null;
  const zone=$('zone-'+pos);zone.classList.remove('clear','caution','danger');
  if(cm!==null)zone.classList.add(cm<=25?'danger':cm<=60?'caution':'clear');
  $('distance-'+pos).textContent=cm!==null?cm+' cm':sensorMapping[pos]?'No echo':'Unmapped';
 }
}

// Station settings: sent with the station's next status message (display only on the car).
for(const id of ['stRoad','stZone','stLight'])$(id).onchange=async()=>{try{await act({action:'station_settings',road_warning:+$('stRoad').value,zone_speed_pwm:+$('stZone').value,traffic_light:+$('stLight').value})}catch(e){error(e.message)}};

// Speedometer: needle = PWM the car is actually commanded now; orange mark = slider setting.
const SPEEDO={cx:150,cy:150,r:118,shown:0};
function speedoPoint(v,rad){const a=(210-240*v/255)*Math.PI/180;return [SPEEDO.cx+rad*Math.cos(a),SPEEDO.cy-rad*Math.sin(a)]}
function speedoArc(v){if(v<=0.5)return '';const [x0,y0]=speedoPoint(0,SPEEDO.r),[x1,y1]=speedoPoint(v,SPEEDO.r);return 'M'+x0.toFixed(1)+' '+y0.toFixed(1)+' A118 118 0 '+((v*240/255)>180?1:0)+' 1 '+x1.toFixed(1)+' '+y1.toFixed(1)}
function drawSpeedo(target,direction){
 SPEEDO.shown+=(target-SPEEDO.shown)*.35;if(Math.abs(target-SPEEDO.shown)<.5)SPEEDO.shown=target;
 const v=SPEEDO.shown,angle=-120+240*v/255;
 $('speedoNeedle').setAttribute('transform','rotate('+angle.toFixed(1)+' 150 150)');
 $('speedoFill').setAttribute('d',speedoArc(v));
 $('speedoValue').textContent=Math.round(v);$('speedoDir').textContent=direction||'stopped';
 const set=+$('pwm').value;$('speedoSetValue').textContent=set;$('speedoSet').setAttribute('transform','rotate('+(-120+240*set/255).toFixed(1)+' 150 150)');
 document.querySelector('.speedo-card').classList.toggle('moving',v>0.5)}
setInterval(()=>{try{const c=snapshot.car||{};drawSpeedo(snapshot.phase==='connected'&&c.direction&&c.direction!=='stopped'?(+c.pwm||0):0,snapshot.phase==='connected'?c.direction:'offline')}catch(e){}},60);


// Mode switch: a click anywhere on it flips Manual <-> Automatic.
(()=>{const row=document.querySelector('.mode-row');if(!row)return;row.style.cursor='pointer';
 row.addEventListener('click',e=>{e.stopPropagation();e.preventDefault();
  const auto=$('automaticDriveMode').getAttribute('aria-pressed')==='true';
  (auto?$('manualDriveMode'):$('automaticDriveMode')).onclick()},true)})();
