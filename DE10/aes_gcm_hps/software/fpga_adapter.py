#!/usr/bin/python3
"""Fixed-size V2X AES-GCM MMIO adapter. Run only after loading aes_hps RBF/DTB."""
import json,mmap,os,struct,sys,time,fcntl
BASE=0xFF210000

def execute(req):
    if req.get('version')!=1 or req.get('op') not in ('encrypt','decrypt'):raise ValueError('Invalid operation')
    key,iv,aad,data,tag=[bytes.fromhex(req[k]) for k in ('key','iv','aad','data','tag')]
    dec=req['op']=='decrypt'
    if [len(key),len(iv),len(aad),len(data),len(tag)]!=[16,12,32,32,16 if dec else 0]:raise ValueError('Invalid lengths')
    with open('/tmp/project-car-aes.lock','w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        fd=os.open('/dev/mem',os.O_RDWR|os.O_SYNC)
        try:
            mm=mmap.mmap(fd,4096,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ|mmap.PROT_WRITE,offset=BASE)
            try:
                def rd(off):return struct.unpack_from('<I',mm,off)[0]
                def wr(off,value):struct.pack_into('<I',mm,off,value)
                if rd(0)!=0xAE5C0001:raise RuntimeError('Wrong FPGA image')
                wr(0,4)
                raw=key+iv+aad+data+(tag if dec else bytes(16))
                for i in range(27):wr(4,i);wr(8,int.from_bytes(raw[i*4:i*4+4],'big'))
                wr(0,3 if dec else 1)
                deadline=time.monotonic()+2
                while not rd(12)&2:
                    if time.monotonic()>deadline:raise RuntimeError('FPGA timeout')
                accepted=bool(rd(12)&4)
                def words(first,count):
                    out=b''
                    for i in range(first,first+count):wr(4,i);out+=rd(8).to_bytes(4,'big')
                    return out
                out=words(32,8) if accepted else b''
                result_tag=words(40,4)
                wr(0,4)
                return dict(version=1,status='ok',backend='fpga',auth_ok=accepted,data=out.hex(),tag=result_tag.hex())
            finally:mm.close()
        finally:os.close(fd)

if __name__=='__main__':
    try:print(json.dumps(execute(json.loads(sys.stdin.read(4097)))))
    except Exception as e:
        print(json.dumps(dict(version=1,status='error',backend='fpga',error=str(e),auth_ok=False,data='')));sys.exit(1)
