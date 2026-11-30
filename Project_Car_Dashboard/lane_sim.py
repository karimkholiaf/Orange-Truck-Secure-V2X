"""Closed-loop lane-following simulation (laptop only; never runs on the car).

A kinematic bicycle car drives a taped track. Each camera frame is rendered from the
calibrated camera geometry in autonomy.CAL, passed through the real detect_lane, and the
real Autopilot issues the steering commands. It answers one question the recorded frames
cannot: does the car end up centred between the two boundaries, and stay there in bends?

Units are lane widths (inner edge to inner edge). Run directly for a summary table:
    python lane_sim.py
"""
import importlib.util
import math
import sys
from pathlib import Path

import cv2
import numpy as np

import autonomy

TAPE=.13            # marking width, measured on the calibration frame (lane widths)
RES=160             # world raster, pixels per lane width


def load_module(path,name):
    """Import another copy of autonomy.py (e.g. a backup) to compare controllers."""
    from importlib.machinery import SourceFileLoader
    spec=importlib.util.spec_from_loader(name,SourceFileLoader(name,str(path)))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def stadium(straight=4.,radius=1.6,clockwise=True,step=.02):
    """Closed centreline: two straights joined by two half circles. Starts mid-straight."""
    pts=[]
    for s in np.arange(0,straight/2,step):pts.append((s,0.))
    for a in np.arange(0,math.pi,step/radius):pts.append((straight/2+radius*math.sin(a),-radius+radius*math.cos(a)))
    for s in np.arange(0,straight,step):pts.append((straight/2-s,-2*radius))
    for a in np.arange(0,math.pi,step/radius):pts.append((-straight/2-radius*math.sin(a),-radius-radius*math.cos(a)))
    for s in np.arange(0,straight/2,step):pts.append((-straight/2+s,0.))
    pts=np.array(pts)
    if not clockwise:pts=pts*np.array([1,-1])
    return pts


class Track:
    def __init__(self,centre):
        self.centre=centre
        d=np.roll(centre,-1,axis=0)-centre;d/=np.linalg.norm(d,axis=1)[:,None]
        normal=np.stack([d[:,1],-d[:,0]],axis=1)        # points to the right of travel
        self.origin=centre.min(axis=0)-3.;size=centre.max(axis=0)+3.-self.origin
        self.grid=np.zeros((int(size[1]*RES),int(size[0]*RES)),np.uint8)
        for sign in (-1,1):
            line=centre+sign*(.5+TAPE/2)*normal
            cv2.polylines(self.grid,[np.round((line-self.origin)*RES).astype(np.int32)],True,255,max(1,int(round(TAPE*RES))))
    def lateral(self,point):
        """Signed distance from the centreline (+ = right of it, in the travel direction)."""
        d=self.centre-point;i=int(np.argmin((d*d).sum(axis=1)))
        a=self.centre[i];b=self.centre[(i+1)%len(self.centre)];t=b-a
        return float(((point[0]-a[0])*t[1]-(point[1]-a[1])*t[0])/np.linalg.norm(t)),i


class Camera:
    """Pinhole camera with the calibrated horizon, straight-ahead column, height and offset."""
    def __init__(self,f=None,pitch_px=0.,yaw_px=0.):
        cal=autonomy.CAL;self.f=f or cal['f']
        rows=np.arange(0,240,dtype=float);cols=np.arange(320,dtype=float)
        d=rows-(cal['yh']+pitch_px);ok=d>1.5
        z=np.where(ok,self.f/cal['k']/np.maximum(d,1.5),0.)
        self.z=np.repeat(z[:,None],320,axis=1);self.x=(cols[None,:]-(cal['xv']+yaw_px))*self.z/self.f-cal['c0']
        self.floor=np.repeat(ok[:,None],320,axis=1)&(self.z<14)
    def render(self,track,position,heading,rng,floor=232,paint=28):
        fwd=np.array([math.cos(heading),math.sin(heading)]);right=np.array([fwd[1],-fwd[0]])
        wx=position[0]+self.z*fwd[0]+self.x*right[0];wy=position[1]+self.z*fwd[1]+self.x*right[1]
        gx=np.clip(((wx-track.origin[0])*RES).astype(np.int32),0,track.grid.shape[1]-1)
        gy=np.clip(((wy-track.origin[1])*RES).astype(np.int32),0,track.grid.shape[0]-1)
        img=np.full((240,320),120.,np.float32)
        img[self.floor]=np.where(track.grid[gy,gx][self.floor]>0,paint,floor)
        img=cv2.GaussianBlur(img,(3,3),0)+rng.normal(0,3,img.shape)
        return cv2.cvtColor(np.clip(img,0,255).astype(np.uint8),cv2.COLOR_GRAY2BGR)


class SimCar:
    guarded=True;clock_offset=0
    def __init__(self):self.steering=94;self.pwm=0;self.stops=0;self.direction=1
    def stop(self):self.pwm=0;self.stops+=1
    def command(self,msg):self.pwm=msg['pwm'];self.steering=msg['steering'];self.direction=-1 if msg.get('direction')=='reverse' else 1


def drive(module=autonomy,track=None,seconds=200.,speed=.16,start_offset=0.,start_heading_deg=0.,
          wheelbase=.8,rear_offset=1.,servo_scale=1.,trim_deg=0.,f=None,pitch_px=0.,yaw_px=0.,
          fps=10.,latency=.1,seed=1,record=None):
    """Returns dict(lateral=[(t,offset)], active, status, stops). Offsets are of the car's
    front (camera) point, + = right of the lane centre."""
    track=track or Track(stadium());camera=Camera(f,pitch_px,yaw_px);rng=np.random.default_rng(seed)
    c=track.centre;t0=c[1]-c[0];heading=math.atan2(t0[1],t0[0])
    right=np.array([math.sin(heading),-math.cos(heading)])
    heading-=math.radians(start_heading_deg)                 # + = car points right of the lane
    front=c[0]+start_offset*right
    rear=front-rear_offset*np.array([math.cos(heading),math.sin(heading)])
    pilot=module.Autopilot();car=SimCar();wheel=0.;dt=.02;now=100.;pending=[];next_frame=now;out=[]
    started=False;frames=0;body=[];rear_lat=[]
    while now<100.+seconds+1.:
        fwd=np.array([math.cos(heading),math.sin(heading)]);front=rear+rear_offset*fwd
        if now>=next_frame:
            image=camera.render(track,front,heading,rng);pending.append((now+latency,now,image));next_frame+=1/fps
        while pending and pending[0][0]<=now:
            _,captured,image=pending.pop(0);sample=module.detect_lane(image);pilot.observe(sample,now=captured);frames+=1
            if record is not None and frames%record[1]==0:record[0].append(sample['overlay'])
        if not started and pilot.streak>=3:pilot.start(car,50,now);started=True;begin=now
        if started:
            pilot.heartbeat(now);pilot.tick(car,now)
            target=math.radians(servo_scale*(94-car.steering)+trim_deg)     # + = right
            wheel+=(target-wheel)*min(1.,dt/.08)
            v=car.direction*speed*car.pwm/50. if car.pwm>0 else 0.   # 14 Nov video: about 0.15 lane widths/s at PWM 50
            heading-=v*math.tan(wheel)/wheelbase*dt;rear=rear+v*dt*fwd
            out.append((now-begin,track.lateral(front)[0]))
            if len(out)%10==0:
                # The whole body, not just the camera: 1.15 long, 0.5 wide, camera at the nose.
                side=np.array([fwd[1],-fwd[0]])
                corners=[track.lateral(front-back*fwd+w*side)[0] for back in (0.,1.15) for w in (-.25,.25)]
                body.append(max(abs(c) for c in corners));rear_lat.append(track.lateral(rear)[0])
            if not pilot.active:break
        now+=dt
    return dict(lateral=out,body=body,rear=rear_lat,active=pilot.active,status=pilot.status,stops=car.stops-1 if started else car.stops,
                events=[(e['kind'],e['reason']) for e in pilot.events])


def summary(run,settle=20.):
    late=np.array([e for t,e in run['lateral'] if t>=settle]) if run['lateral'] else np.array([0.])
    if not len(late):late=np.array([e for t,e in run['lateral']])
    return dict(mean=round(float(late.mean()),3),worst=round(float(np.abs(late).max()),3),
                body=round(max(run.get('body') or [0.]),3),   # farthest any body corner got from the lane centre; 0.5 = on the line

                seconds=round(run['lateral'][-1][0],1) if run['lateral'] else 0.,active=run['active'],
                pauses=sum(kind=='pause' for kind,_ in run['events']),reverses=sum(kind=='reverse' for kind,_ in run['events']),status=run['status'])


if __name__=='__main__':
    modules=[('new',autonomy)]
    for path in sys.argv[1:]:modules.append((Path(path).name,load_module(path,'autonomy_compare')))
    cases=[('straight start 0.25 right of centre',dict(track=Track(stadium(straight=30.)),seconds=60.,start_offset=.25,settle=30.)),
           ('straight start 0.25 left, 8 deg off',dict(track=Track(stadium(straight=30.)),seconds=60.,start_offset=-.25,start_heading_deg=-8,settle=30.)),
           ('clockwise lap, bend radius 1.6',dict(seconds=200.)),
           ('anticlockwise lap, bend radius 1.6',dict(track=Track(stadium(clockwise=False)),seconds=200.)),
           ('clockwise lap, steering trim 4 deg right',dict(seconds=200.,trim_deg=4.)),
           ('clockwise lap, true focal 95 px',dict(seconds=200.,f=95.)),
           ('clockwise lap, true focal 140 px',dict(seconds=200.,f=140.)),
           ('clockwise lap, tight bend radius 1.4',dict(track=Track(stadium(radius=1.4)),seconds=200.)),
           ('clockwise, radius 2.4, wheelbase 0.8, servo 0.8x',dict(track=Track(stadium(radius=2.4)),seconds=225.,wheelbase=.8,rear_offset=.8,servo_scale=.8)),
           ('clockwise lap, servo 1.3x, double speed',dict(seconds=150.,servo_scale=1.3,speed=.3)),
           ('clockwise lap, camera pitched 8 px, yawed 6 px',dict(seconds=200.,pitch_px=8.,yaw_px=6.))]
    for label,kwargs in cases:
        settle=kwargs.pop('settle',20.)
        for name,module in modules:
            print('%-42s %-24s %s'%(label,name,summary(drive(module=module,**kwargs),settle)))
