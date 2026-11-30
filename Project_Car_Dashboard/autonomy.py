"""Lane-following controller: one camera owner, bounded commands, explicit start.

Detector (2026-11-14 rewrite): the lane is measured from the INNER EDGES of the two
markings, so a marking that runs off the side of the image still counts (its inner
edge is visible even when its centre is not). Every image row that shows both edges
gives the camera position as a fraction of the lane, (centre-xv)/width, which does
not depend on camera pitch or height. Steering is pure pursuit to the lane centre a
short, fixed distance ahead, so a bend seen far ahead no longer turns the car early.
"""
import time
import numpy as np

SINGLE_ENTRY_S=1.5 # a one-boundary frame may take over only this soon after a two-boundary frame
SINGLE_JUMP=.2    # max frame-to-frame move of that boundary (lane widths) to stay the same line

# Calibration frame 2026-11-12 13:42 (car centred and straight on a straight section;
# results/lane_cal_20261112/straight.jpg), refitted on marking INNER edges.
# 320x240 analysis pixels: horizon row yh, straight-ahead column xv, inner lane width
# growth k (px per row below the horizon), camera lateral offset c0 (lane widths).
# f (focal length, px) only scales forward distance. 115 is a rough estimate from how much
# wider the marking looks where it runs at an angle (recorded 12 Nov runs: about 105-130).
CAL=dict(yh=115.85,xv=171.02,k=3.669,c0=0.0248,f=115.)
LOOKAHEAD=.6      # pursuit target distance ahead of the camera (lane widths)
# Car size from the 14 Nov overhead video: body about 1.15 lane widths long and 0.5 wide.
NOSE=.2           # camera (front bumper) ahead of the front axle (lane widths)
CAR_REACH=1.0     # camera to rear axle (lane widths)
WHEELBASE=.8      # front axle to rear axle (lane widths)
# In a bend the rear of a long car runs INSIDE the path of its front by about
# CAR_REACH^2 x curvature / 2 (14 Nov overhead video: front in the lane, rear on the inner
# line in every turn). So in a bend aim the front this fraction of that distance toward the
# OUTSIDE of the bend, which brings the middle of the body back to the lane centre.
SWING=.6
SWING_MAX=.2      # most the front is ever moved off the lane centre (lane widths)
SWING_S=1.0       # the bend is judged from steering averaged over about this long (s)
PARK_SHIFT=.22    # parking: car centre this far right of the lane centre (car half width ~0.25, so
                  # its right side ends just inside the right line)
PARK_PWM=60       # slow while pulling over
PARK_DONE=.05     # parked when within this of the parking position ...
PARK_STRAIGHT=6.  # ... and within this many degrees of the lane direction
PARK_SETTLE_S=.25 # ... for this long
PARK_MAX_S=15.    # stop anyway after this long of actual parking (both lines seen) ...
PARK_WAIT_S=45.   # ... or this long in total (includes following a bend before pulling over)
PARK_PASS_S=.2    # smooth pull-over: 1) keep following the lane this long after the sign ...
PARK_RAMP_S=1.5   # 2) ... then glide right over this long (S-curve: the aim point moves along a smoothstep) ...
                  # 3) ... then hold the parking line until straight and settled, and stop
PARK_HOLD_S=.8    # lane hidden this long while parking: keep the last steering; longer: stop where it is
HOLD_S=.6         # a sign held up in front of the camera (or the hand holding it) may hide or
                  # fake lane edges: keep steering on the last good lane for at most this long
HOLD_JUMP=.25     # while a sign is in view, a lane centre this far (lane widths) from the last one is not trusted
SINGLE_HALF=.42   # with one boundary visible keep this far from it. In a bend that line is
                  # the OUTER one, so the long body swings wide and the rear clears the inner corner.
STEER_MIN=64;STEER_MAX=124   # servo limits used (firmware allows 60-130; straight is 94)
TURN_BOOST=.6     # extra motor PWM fraction at full steering lock (turning drags the car to a stall)
STALL_S=1.2       # steering hard and the lane picture frozen this long = stalled
STALL_STEP=5;STALL_MAX=45    # PWM added per STALL_S while stalled, and its cap
PWM_MAX=150       # absolute cap on what Automatic may command
SINGLE_LINE_S=60. # max time steering from one boundary since the last two-boundary frame
NOSE_AT_LINE=.08  # a boundary this close to straight ahead of the camera = the car ran wide
REVERSE_S=2.0     # length of one back-up (s); wheels turned the other way so the nose swings into the bend
REVERSE_PWM=1.3   # back-up power relative to the selected PWM
REVERSE_TRIES=3   # back-ups allowed within REVERSE_WINDOW_S before giving up
REVERSE_WINDOW_S=40.
STEER_GAIN=.9     # servo degrees per degree of wanted wheel angle
MARGIN=.2         # keep-off distance from a boundary (lane widths)
MARGIN_GAIN=40.   # extra servo degrees per lane width inside the margin
K_INTEGRAL=4.     # servo deg per (lane width * second) of persistent offset
I_LIMIT=6.        # cap on the integral correction (servo deg)
SMOOTH=.6         # weight of the newest frame in the steering filter
STEER_STEP=8      # max servo change per command (deg)
TOP_ROW=128;BOTTOM_ROW=236;ROW_STEP=4


def servo_angle(delta,left_u=None,right_u=None):
    """delta: wheel angle wanted, degrees, + = right. Servo: 94 straight, larger = left.
    Inside MARGIN of a boundary never steer toward it, and push away proportionally."""
    angle=94-STEER_GAIN*delta
    if right_u is not None and right_u<MARGIN:angle=max(angle,94)+MARGIN_GAIN*(MARGIN-right_u)
    if left_u is not None and left_u>-MARGIN:angle=min(angle,94)-MARGIN_GAIN*(MARGIN+left_u)
    return int(round(max(STEER_MIN,min(STEER_MAX,angle))))


def lane_mask(gray):
    """Marking pixels (either polarity) or None when the floor has no usable contrast."""
    import cv2
    roi=gray[136:232]
    low,high=np.percentile(roi,(2,98))     # a marking may cover only a few percent of the floor
    if high-low<35:return None
    dark=np.median(roi)>(low+high)/2      # markings are the minority: dark paint on a bright floor
    threshold=low+(.38 if dark else .62)*(high-low)
    mask=(gray<threshold) if dark else (gray>threshold)
    # Recover shaded/distant paint by local contrast, not one global cutoff.
    kernel=cv2.getStructuringElement(cv2.MORPH_RECT,(41,9))
    contrast=cv2.morphologyEx(gray,cv2.MORPH_BLACKHAT if dark else cv2.MORPH_TOPHAT,kernel)
    return mask|((contrast>24)&((gray<high-15) if dark else (gray>low+15)))


def track_chains(mask):
    """Follow each marking up the image. A chain is a list of (first_x,last_x,y) runs,
    nearest row first. Runs touching the image border are kept: their inner edge is real."""
    open_chains=[];closed=[]
    for y in range(BOTTOM_ROW,TOP_ROW-1,-ROW_STEP):
        row=np.mean(mask[y-2:y+3],axis=0)>.6
        change=np.diff(np.r_[False,row,False].astype(np.int8))
        runs=[(int(a),int(b)-1) for a,b in zip(np.where(change==1)[0],np.where(change==-1)[0]) if 3<=b-a<=150]
        used=set();still_open=[]
        for chain in sorted(open_chains,key=len,reverse=True):
            a0,b0,y0=chain[-1];c0=(a0+b0)/2;predicted=c0
            if len(chain)>1:
                a1,b1,y1=chain[-2];predicted+=(c0-(a1+b1)/2)/(y0-y1)*(y-y0)
            best=None
            for i,(a,b) in enumerate(runs):
                if i in used:continue
                c=(a+b)/2;touching=y0-y==ROW_STEP and min(b,b0)-max(a,a0)>=-6
                if touching or (abs(c-predicted)<32 and abs(c-c0)<55):
                    cost=abs(c-predicted)-(40 if touching else 0)
                    if best is None or cost<best[0]:best=(cost,i)
            if best:
                used.add(best[1]);chain.append(runs[best[1]]+(y,));still_open.append(chain)
            elif y0-y>24:closed.append(chain)
            else:still_open.append(chain)
        open_chains=still_open+[[run+(y,)] for i,run in enumerate(runs) if i not in used]
    return closed+open_chains


def inner_edge(chain,side):
    """(rows ascending, x) of the edge facing the lane: the right edge of a left boundary,
    the left edge of a right boundary. None unless enough of the marking is really seen."""
    points=[(y,b if side=='left' else a) for a,b,y in chain if (b<317 if side=='left' else a>2)]
    if sum(a>2 and b<317 for a,b,_ in chain)<3:
        # Seen only where it is cut by the image border. Real paint has an inner edge that
        # comes well into the image and slants; a dark image border is a thin straight strip.
        xs=[x for _,x in points]
        if not xs or max(xs)-min(xs)<12 or sum(12<=x<=307 for x in xs)<3:return None
    if len(points)<5 or points[0][0]-points[-1][0]<16 or points[0][0]<148:return None
    points.reverse()
    return np.array([p[0] for p in points],float),np.array([p[1] for p in points],float)


def edge_at(edge,rows):
    """Edge x at the given rows; at most a few pixels of straight continuation past its ends."""
    y,x=edge;out=np.interp(rows,y,x)
    low=rows<y[0];high=rows>y[-1]
    out[low]=x[0]+(x[1]-x[0])/(y[1]-y[0])*(rows[low]-y[0])
    out[high]=x[-1]+(x[-1]-x[-2])/(y[-1]-y[-2])*(rows[high]-y[-1])
    return out


def lane_measure(u,z):
    """Lane-centre points -> offset, heading and the pure-pursuit wheel angle.
    u = lane centre relative to the car in lane widths (+ = centre is to the right),
    z = forward distance from the camera in lane widths."""
    order=np.argsort(z);u=u[order];z=z[order]
    offset=float(np.mean(u[:3]))
    near=z<=z[0]+.3
    if near.sum()<3:near=np.arange(len(z))<3
    heading=float(np.degrees(np.arctan(np.polyfit(z[near],u[near],1)[0]))) if z[near].max()-z[near].min()>.02 else 0.
    zt=float(min(max(LOOKAHEAD,z[0]),z[-1]))
    window=np.abs(z-zt)<=.15
    if window.sum()>=3 and z[window].max()-z[window].min()>.05:ut=float(np.polyval(np.polyfit(z[window],u[window],1),zt))
    else:ut=float(np.interp(zt,z,u))
    # Point the front wheels at the target point. (Pure pursuit about the rear axle was
    # far too gentle for this long car: 14 Nov it let the car run 0.44 lane widths wide.)
    delta=float(np.degrees(np.arctan2(ut,zt+NOSE)))
    return dict(offset=round(offset,3),heading_deg=round(heading,1),target_u=round(ut,3),target_z=round(zt,2),
                steer_deg=round(delta,2),z=round(float(z[0]),2))


def sign_mask(shape,boxes,frame_shape):
    """True where lane pixels must be ignored: each detected sign box (frame pixels), padded,
    and extended downwards where the hand / arm holding the phone is."""
    keep=np.ones(shape,bool)
    if not boxes:return keep
    sx=shape[1]/frame_shape[1];sy=shape[0]/frame_shape[0]
    for x,y,w,h in boxes:
        x0=int((x-.25*w)*sx);x1=int((x+1.25*w)*sx);y0=int((y-.2*h)*sy);y1=int((y+2.2*h)*sy)
        keep[max(0,y0):max(0,y1),max(0,x0):max(0,x1)]=False
    return keep
def detect_lane(frame,ignore=None):
    """Find both lane boundaries (inner edges of the markings) and the steering they imply.
    ignore: sign boxes [x,y,w,h] in frame pixels whose area (and the hand below it) is not lane."""
    import cv2
    img=cv2.resize(frame,(320,240),interpolation=cv2.INTER_AREA)
    gray=cv2.GaussianBlur(cv2.cvtColor(img,cv2.COLOR_BGR2GRAY),(3,3),0)
    overlay=frame.copy();sx=frame.shape[1]/320;sy=frame.shape[0]/240
    def result(valid,reason,**extra):
        return dict(valid=valid,steering=94,reason=reason,overlay=overlay,**extra)
    def dots(rows,xs,colour,radius=3):
        for x,y in zip(xs,rows):cv2.circle(overlay,(int(x*sx),int(y*sy)),radius,colour,-1)
    mask=lane_mask(gray)
    if mask is None:return result(False,'Insufficient lane contrast')
    if ignore:
        mask=mask&sign_mask(mask.shape,ignore,frame.shape)
        for x,y,w,h in ignore:
            cv2.rectangle(overlay,(int(x-.25*w),int(y-.2*h)),(int(x+1.25*w),int(y+2.2*h)),(160,160,160),1)
    chains=track_chains(mask)
    lefts=[e for e in (inner_edge(c,'left') for c in chains) if e]
    rights=[e for e in (inner_edge(c,'right') for c in chains) if e]
    best=None
    for left in lefts:
        for right in rights:
            near=min(left[0][-1],right[0][-1]);far=max(left[0][0],right[0][0])
            if near<=far:continue
            # Staggered dashes: at most 8 analysis pixels of continuation per side,
            # only when the two observed ranges already overlap.
            if near-far<16:
                extension=(16-(near-far))/2
                if extension>8:continue
                near+=extension;far-=extension
            rows=np.arange(near,far-.01,-ROW_STEP);lx=edge_at(left,rows);rx=edge_at(right,rows);width=rx-lx
            if width[0]<=12:continue
            # Use the lane only while it keeps narrowing with distance: past the apex of a
            # sharp bend a horizontal slice no longer measures the lane.
            keep=1
            while keep<len(rows) and 12<width[keep]<=width[keep-1]*1.08 and width[keep]<=width[:keep].min()*1.15:keep+=1
            if keep<4:continue
            rows,lx,rx,width=rows[:keep],lx[:keep],rx[:keep],width[:keep]
            ratio=width/(CAL['k']*(rows-CAL['yh']))
            if not (.42<=np.median(ratio)<=2.5 and ratio.min()>.3):continue
            position=((lx[0]+rx[0])/2-CAL['xv'])/width[0]-CAL['c0']
            if abs(position)>.6:continue                         # the camera must be inside this lane
            score=keep+.3*(len(left[0])+len(right[0]))-5*abs(position)
            if best is None or score>best[0]:best=(score,rows,lx,rx,width,ratio,left,right)
    if best is None:
        # Exactly one boundary: report it so the controller can steer along it for a
        # bounded time, half a calibrated lane width inside it.
        singles=[]
        for side,group in (('left',lefts),('right',rights)):
            for rows,xs in group:
                width=CAL['k']*(rows-CAL['yh']);u=(xs-CAL['xv'])/width-CAL['c0']
                # Side comes from where the marking sits beside the car at its nearest row.
                if (u[-1]<0)==(side=='left'):singles.append((len(rows)+(rows[-1]-rows[0])/8,side,rows,xs,width,float(u[-1])))
        singles.sort(key=lambda s:s[0],reverse=True)
        # Ambiguous unless one side clearly dominates (a short far piece of the other
        # boundary must not veto a long, near one).
        rival=max([s[0] for s in singles if s[1]!=singles[0][1]],default=0.) if singles else 0.
        if singles and rival<.5*singles[0][0]:
            _,side,rows,xs,width,u_near=singles[0]
            dots(rows,xs,(0,0,255))
            # Lane centre = half a lane width from the boundary, measured square to it on
            # the floor (a horizontal image slice would be wrong where the line bends).
            z=CAL['f']/width;u=(xs-CAL['xv'])/width-CAL['c0']
            if len(u)>=7:u=np.convolve(np.r_[u[0],u[0],u,u[-1],u[-1]],np.ones(5)/5,'valid')
            du=np.gradient(u);dz=np.gradient(z);norm=np.hypot(du,dz)+1e-9
            if dz.sum()<0:du,dz=-du,-dz                                # tangent pointing away from the car
            sign=SINGLE_HALF if side=='left' else -SINGLE_HALF                          # (dz,-du) is its right-hand normal
            lane=lane_measure(u+sign*dz/norm,z-sign*du/norm)
            angle=servo_angle(lane['steer_deg'],u_near if side=='left' else None,u_near if side=='right' else None)
            return result(False,'Only %s boundary visible'%side,single=dict(lane,side=side,u=round(u_near,3),steering=angle,support=len(rows)))
        return result(False,'Two supported lane tracks required')
    _,rows,lx,rx,width,ratio,left,right=best
    for edge in (left,right):
        cv2.polylines(overlay,[np.array([(int(x*sx),int(y*sy)) for y,x in zip(*edge)],np.int32)],False,(0,255,0),3)
    dots(rows,lx,(0,200,255),2);dots(rows,rx,(0,200,255),2);dots(rows,(lx+rx)/2,(255,160,0),2)
    # Distance from the measured width, f/width: independent of camera pitch and height.
    lane=lane_measure(((lx+rx)/2-CAL['xv'])/width-CAL['c0'],CAL['f']/width)
    target=int(np.argmin(np.abs(CAL['f']/width-lane['target_z'])))
    cv2.circle(overlay,(int((lx[target]+rx[target])/2*sx),int(rows[target]*sy)),7,(255,0,255),2)
    # Clearance to each boundary at ITS nearest visible row (calibrated ground model),
    # which is closer to the car than the nearest row showing both.
    lu,ru=(float((e[1][-1]-CAL['xv'])/(CAL['k']*(e[0][-1]-CAL['yh']))-CAL['c0']) for e in (left,right))
    lane.update(width=round(float(np.median(ratio)),2),left_u=round(lu,3),right_u=round(ru,3))
    return dict(valid=True,steering=servo_angle(lane['steer_deg'],lu,ru),reason='Both lane boundaries supported',overlay=overlay,
                support_bands=[len(left[0]),len(right[0])],lane=lane)


class Autopilot:
    def __init__(self):
        self.traffic=None;self.traffic_hold=False;self.traffic_state={};self.traffic_cap=PWM_MAX
        self.active=False;self.lease=0.;self.last_command=0.;self.pwm=50
        self.recovery_since=None
        self.status='Ready to select Automatic';self.streak=0;self.sample={};self.frame_at=0.
        # Diagnostic trail: every start/pause/resume/stop with its exact cause.
        self.events=[];self.event_count=0;self.started_at=None;self.commands_sent=0
        self.last_lane=None;self.last_single=None;self.single_mode=False;self.filt=None;self.integral=0.;self.filt_at=None
        self.trace=[];self.last_control={};self.parking_since=None;self.park_ok_since=None;self.bend=0.;self.reverse_until=None;self.reverse_angle=94;self.reverses=[];self.reentry=None;self.single_streak=0;self.stall_ref=None;self.stall_boost=0
    def record(self,kind,reason,now=None):
        now=time.monotonic() if now is None else now
        s=self.sample
        event=dict(kind=kind,reason=reason,wall=time.time(),run_s=None if self.started_at is None else round(now-self.started_at,3),
                   frame_age_s=round(now-self.frame_at,3),lease_age_s=round(now-self.lease,3),
                   lane_valid=bool(s.get('valid')),lane_reason=s.get('reason'),steering=s.get('steering'),
                   support=s.get('support_bands'),streak=self.streak,pwm=self.pwm,commands_sent=self.commands_sent)
        self.event_count+=1;event['seq']=self.event_count
        self.events.append(event);del self.events[:-50]
        return event
    def observe(self,sample,now=None):
        now=time.monotonic() if now is None else now
        sample=self.hold_through_sign(sample,now)
        self.sample=sample;self.frame_at=now
        self.streak=self.streak+1 if sample.get('valid') else 0
        self.single_streak=self.single_streak+1 if sample.get('single') else 0
        lane=sample.get('lane')
        if sample.get('valid') and lane and lane.get('width'):self.last_lane=dict(lane,at=self.frame_at)
    def hold_through_sign(self,sample,now):
        """While a sign is held in front of the camera, a lost or jumping lane is the sign / hand,
        not the road: reuse the last good two-boundary frame for up to HOLD_S."""
        good=getattr(self,'last_good',None)
        if sample.get('valid') and not sample.get('occluded'):
            self.last_good=(now,sample);return sample
        if not sample.get('occluded') or good is None or now-good[0]>HOLD_S:
            if sample.get('valid'):self.last_good=(now,sample)
            return sample
        if sample.get('valid'):
            jump=abs(sample['lane']['offset']-good[1]['lane']['offset'])
            if jump<HOLD_JUMP:
                self.last_good=(now,sample);return sample
        held=dict(good[1],held=True,reason='Sign in view: keeping the last lane')
        held['overlay']=sample.get('overlay')
        return held
    def cancel(self,car,reason='Stopped',now=None):
        if self.active:self.record('stop',reason,now)
        self.active=False;self.recovery_since=None;self.reverse_until=None;self.status=reason;car.stop()
    def start(self,car,pwm,now=None):
        if self.traffic is not None:self.traffic.fresh_start()   # a new start forgets signs from earlier runs
        self.parking_since=None
        now=time.monotonic() if now is None else now
        if not car.guarded:raise ValueError('Arduino watchdog required')
        if self.traffic is not None:
            check=self.traffic.decision(now,pwm)
            if check['hold']:raise ValueError(check['reason'])
        if type(pwm)!=int or not 1<=pwm<=PWM_MAX:raise ValueError('Automatic motor output must be 1-150 PWM')
        if self.streak<3 or now-self.frame_at>.5:raise ValueError('Place camera over a clear marked lane before starting')
        car.stop();self.bend=0.;self.last_single=None;self.reverse_until=None;self.reverses=[];self.reentry=None;self.stall_ref=None;self.stall_boost=0;self.filt=None;self.integral=0.;self.filt_at=None;self.pwm=pwm;self.lease=now;self.active=True;self.recovery_since=None;self.status='Following lane'
        self.started_at=now;self.commands_sent=0;self.record('start','Operator start',now)
    def filtered_angle(self,steer_deg,offset,left_u=None,right_u=None,now=None,target=None):
        now=time.monotonic() if now is None else now
        dt=0. if self.filt_at is None else min(.3,max(0.,now-self.filt_at));self.filt_at=now
        # How hard the car has been turning lately = how sharp the bend is (+ = right).
        if self.filt is not None:self.bend+=min(1.,dt/SWING_S)*(self.filt-self.bend)
        swing=max(-SWING_MAX,min(SWING_MAX,SWING*CAR_REACH**2*np.tan(np.radians(max(-40.,min(40.,self.bend))))/WHEELBASE/2))
        if target is not None:
            # Aim the front at a point moved toward the outside of the bend.
            steer_deg=float(np.degrees(np.arctan2(target[0]-swing+self.park_shift(now),target[1]+NOSE)))
        # Exponential smoothing so one noisy frame cannot swing the wheels lock to lock.
        self.filt=steer_deg if self.filt is None else self.filt+SMOOTH*(steer_deg-self.filt)
        # Integral of persistent offset cancels a constant bias (steering trim, camera yaw)
        # that would otherwise make the car creep to one side. Bounded; reset on start.
        # The intended swing is not an error, so it is not integrated.
        # While parking, the target is the parking line (PARK_SHIFT right), so that is what it corrects toward.
        self.integral=max(-I_LIMIT,min(I_LIMIT,self.integral+K_INTEGRAL*(offset-swing+self.park_shift(now))*dt))
        self.last_control=dict(offset=round(offset,3),steer_deg=round(self.filt,1),integral=round(self.integral,2),swing=round(float(swing),3))
        return servo_angle(self.filt+self.integral/STEER_GAIN,left_u,right_u)
    def drive_pwm(self,angle,now):
        """Motor PWM for this command. Turning needs more torque than driving straight, so
        scale with steering; and if the car is steering hard but what the camera measures
        has stopped changing, it has stalled: add power step by step until it moves again."""
        turn=min(1.,abs(angle-94)/30.)
        measured=self.sample.get('lane') or self.sample.get('single') or {}
        key=(measured.get('offset'),measured.get('steer_deg'))
        if turn<.4 or None in key:self.stall_ref=None;self.stall_boost=max(0,self.stall_boost-1)
        elif self.stall_ref is None or abs(key[0]-self.stall_ref[0])>.03 or abs(key[1]-self.stall_ref[1])>1.:
            if self.stall_ref is not None:self.stall_boost=max(0,self.stall_boost-STALL_STEP)   # it moved
            self.stall_ref=(key[0],key[1],now)
        elif now-self.stall_ref[2]>=STALL_S:
            self.stall_boost=min(STALL_MAX,self.stall_boost+STALL_STEP);self.stall_ref=(key[0],key[1],now)
        pwm=int(min(PWM_MAX,round(self.traffic_state.get('target_pwm',self.pwm)*(1+TURN_BOOST*turn))+self.stall_boost))
        return min(pwm,PARK_PWM) if self.parking_since is not None else pwm
    def park_shift(self,now):
        """How far right of the lane centre the car aims while parking: 0 while passing the
        sign, then a smoothstep (gentle start, gentle finish = S-curve) up to PARK_SHIFT."""
        if self.parking_since is None:return 0.
        u=min(1.,max(0.,(self.park_clock(now)-PARK_PASS_S)/PARK_RAMP_S))
        return PARK_SHIFT*u*u*(3-2*u)
    def park_clock(self,now):
        """Parking time that counts only while both lane lines are seen: in a bend (one line)
        the manoeuvre waits, and continues smoothly on the straight after it."""
        last=getattr(self,'park_clock_at',None);self.park_clock_at=now
        if last is not None and now>last and self.sample.get('valid') and not self.traffic_hold:self.park_t=getattr(self,'park_t',0.)+min(.3,now-last)
        return getattr(self,'park_t',0.)
    def park_stage(self,now):
        t=self.park_clock(now)
        return 'pass' if t<PARK_PASS_S else 'glide' if t<PARK_PASS_S+PARK_RAMP_S else 'straighten'
    def park_finished(self,car,now):
        """Smooth pull-over: pass the sign, glide right, straighten up beside the right line, stop."""
        lane=self.sample.get('lane') if self.sample.get('valid') else None
        if lane is not None or self.sample.get('single'):self.park_seen=now
        stage=self.park_stage(now);why=None
        if self.park_clock(now)>PARK_MAX_S or now-self.parking_since>PARK_WAIT_S:why='Parked (time limit reached)'
        elif lane is None:
            if now-getattr(self,'park_seen',self.parking_since)>PARK_HOLD_S:why='Parked (lane lost while pulling over)'
            elif self.sample.get('single'):stage='pass'   # in a bend: follow the line, pull over once both lines are back
        elif stage=='straighten':
            # offset = lane centre relative to the car; parked when the car is PARK_SHIFT right of it and straight
            close=abs(lane['offset']+PARK_SHIFT)<PARK_DONE and abs(lane['heading_deg'])<PARK_STRAIGHT
            if not close:self.park_ok_since=None
            elif self.park_ok_since is None:self.park_ok_since=now
            elif now-self.park_ok_since>=PARK_SETTLE_S:why='Parked beside the right line'
        if why:
            self.parking_since=None
            self.cancel(car,why,now);return True
        self.status={'pass':'Parking: passing the sign','glide':'Parking: gliding to the right side',
                     'straighten':'Parking: straightening up'}[stage]
        return False
    def park_coast(self,car,now):
        """Lane hidden for a moment while parking: keep the last steering at parking speed."""
        if now-self.last_command>=.12:
            car.command(dict(action='drive',direction='forward',pwm=int(min(PARK_PWM,self.traffic_cap)),steering=car.steering,sent_at=time.time()+getattr(car,'clock_offset',0)))
            self.last_command=now;self.commands_sent+=1
    def start_reverse(self,car,why,now):
        """Back up a little with the wheels turned the other way, then look again: what a
        driver does after taking a bend too wide. Bounded: few tries, short, same stop rules."""
        if self.commands_sent<10 or self.parking_since is not None:return False   # not really driving yet / parking
        self.reverses=[t for t in self.reverses if now-t<REVERSE_WINDOW_S]
        if len(self.reverses)>=REVERSE_TRIES:return False
        turn=car.steering-94;single=self.sample.get('single') or self.last_single
        if abs(turn)<10 and single:turn=-20 if single['side']=='left' else 20   # line on the left: nose must go right
        self.reverse_angle=int(max(STEER_MIN,min(STEER_MAX,94-max(-30,min(30,turn*1.5)))))
        self.reentry=single['side'] if single else None
        self.reverses.append(now);self.reverse_until=now+REVERSE_S;self.single_mode=False;car.stop()
        self.record('reverse',why,now);self.status='Backing up to retake the bend';return True
    def single_steering(self,now):
        """Steer along the one visible boundary, only shortly after a two-boundary frame."""
        single=self.sample.get('single');ref=self.last_lane
        if not single or not ref or now-ref['at']>SINGLE_LINE_S:return None
        side=single['side'];u=single['u'];last=self.last_single
        if last and last['side']==side and now-last['at']<=.5:
            # Already following this line: it may only move a little between frames.
            if abs(u-last['u'])>SINGLE_JUMP:return None
        else:
            # Taking over: the line must be where that side's boundary just was.
            previous=ref.get(side+'_u')
            if previous is None or now-ref['at']>SINGLE_ENTRY_S or abs(u-previous)>.35:return None
        self.last_single=dict(side=side,u=u,at=now)
        return self.filtered_angle(single['steer_deg'],single['offset'],u if side=='left' else None,u if side=='right' else None,now,(single['target_u'],single['target_z']) if 'target_u' in single else None)
    def heartbeat(self,now=None):
        if self.active:self.lease=time.monotonic() if now is None else now
    def tick(self,car,now=None):
        now=time.monotonic() if now is None else now
        if not self.active:return
        if now-self.lease>.8:self.cancel(car,'Stopped: app heartbeat lost',now);return
        if now-self.frame_at>.5:
            self.cancel(car,'Stopped: camera stale',now);return
        if self.traffic is not None:
            self.traffic_state=self.traffic.decision(now,self.pwm,active=True)
            self.traffic_cap=self.traffic_state['pwm_cap']
            if self.traffic_state.get('park'):
                if self.parking_since is None:
                    self.parking_since=now;self.park_ok_since=None;self.park_seen=now;self.integral=0.;self.park_t=0.;self.park_clock_at=now
                    self.record('park','Parking sign: passing it, then pulling over to the right side',now)
                if self.park_finished(car,now):return
                if not self.sample.get('valid') and not self.sample.get('single'):self.park_coast(car,now);return
            if self.traffic_state['hold']:
                if not self.traffic_hold:self.record('traffic_stop',self.traffic_state['reason'],now)
                self.traffic_hold=True;self.reverse_until=None;self.stall_ref=None;self.stall_boost=0
                car.stop();self.status=self.traffic_state['reason'];return
            if self.traffic_hold:
                self.traffic_hold=False;self.recovery_since=now;self.reentry=None
                self.filt=None;self.integral=0.;self.filt_at=None
                self.record('traffic_release','Traffic hold cleared; checking lane',now)
        if self.reverse_until is not None:
            if now<self.reverse_until:
                if now-self.last_command>=.12:
                    car.command(dict(action='drive',direction='reverse',pwm=int(min(PWM_MAX,self.traffic_cap,self.traffic_state.get('target_pwm',self.pwm)*REVERSE_PWM)),steering=self.reverse_angle,sent_at=time.time()+getattr(car,'clock_offset',0)))
                    self.last_command=now;self.commands_sent+=1
                return
            # Backed up: stop, then the normal rule (a steady lane view within 2 s) decides.
            self.reverse_until=None;car.stop();self.recovery_since=now;self.filt=None;self.stall_ref=None
            if self.last_lane:self.last_lane['at']=now
            return
        target=None
        if self.recovery_since is not None and self.reentry and self.single_streak>=3 and (self.sample.get('single') or {}).get('side')==self.reentry:
            # After a back-up the same single boundary, seen steadily, is enough to continue.
            single=self.sample['single'];self.last_single=dict(side=single['side'],u=single['u'],at=now)
            self.recovery_since=None;self.reentry=None;self.record('resume','Boundary reacquired after backing up',now)
        if not self.sample.get('valid') and self.recovery_since is None:
            target=self.single_steering(now)
            if target is not None:
                if not self.single_mode:self.single_mode=True;self.record('single','Steering from '+self.sample['single']['side']+' boundary only',now)
                self.status='Following one boundary'
        if target is None and self.single_mode and self.sample.get('valid'):
            self.single_mode=False;self.record('resume','Both boundaries visible again',now);self.status='Following lane'
        if target is None and (not self.sample.get('valid') or self.recovery_since is not None):
            self.single_mode=False
            if self.recovery_since is None:
                if self.start_reverse(car,'Lane lost: '+str(self.sample.get('reason')),now):return
                self.recovery_since=now;car.stop();self.record('pause','Lane invalid: '+str(self.sample.get('reason')),now)
            if now-self.recovery_since>=2:
                self.cancel(car,'Stopped: lane recovery timed out',now);return
            if not self.sample.get('valid') or self.streak<3:
                self.status='Paused: reacquiring lane (motors stopped)';return
            self.recovery_since=None;self.status='Following lane';self.record('resume','Lane reacquired',now)
        
        if now-self.last_command<.12:return
        seen=self.sample.get('lane') or self.sample.get('single') or {}
        close=[u for u in (seen.get('left_u'),seen.get('right_u'),seen.get('u')) if u is not None and abs(u)<NOSE_AT_LINE]
        if close and self.start_reverse(car,'Boundary dead ahead (%.2f lane widths): ran wide'%close[0],now):return
        if target is None:
            lane=self.sample.get('lane')
            target=self.filtered_angle(lane['steer_deg'],lane['offset'],lane['left_u'],lane['right_u'],now,(lane['target_u'],lane['target_z']) if 'target_u' in lane else None) if lane else self.sample['steering']
        angle=max(car.steering-STEER_STEP,min(car.steering+STEER_STEP,target))
        pwm=min(self.traffic_cap,self.drive_pwm(angle,now))
        car.command(dict(action='drive',direction='forward',pwm=pwm,steering=angle,sent_at=time.time()+getattr(car,'clock_offset',0)))
        self.trace.append(dict(t=round(now-(self.started_at or now),2),target=target,angle=angle,pwm=pwm,stall=self.stall_boost,
                               single=self.single_mode,**self.last_control));del self.trace[:-400]
        self.last_command=now;self.commands_sent+=1
    def state(self):
        if self.traffic is not None:self.traffic_state=self.traffic.decision(time.monotonic(),self.pwm)
        return dict(traffic=self.traffic_state,active=self.active,status=self.status,lane_valid=self.streak>=3 and time.monotonic()-self.frame_at<.5,steering=self.sample.get('steering',94),pwm=self.pwm,reason=self.sample.get('reason','Waiting for camera'))
