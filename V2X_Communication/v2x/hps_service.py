"""HPS service boundary. Model is opt-in; DE10 adapter lives in DE10/aes_gcm_hps."""
import argparse
import json
from pathlib import Path
import socketserver
import subprocess
import sys
from . import rpc


def validate(request):
    if set(request)!=set(('version','op','key','iv','aad','data','tag')) or request['version']!=1:
        raise ValueError('Invalid request schema')
    if request['op'] not in ('encrypt','decrypt'):raise ValueError('Invalid operation')
    values=[bytes.fromhex(request[k]) for k in ('key','iv','aad','data','tag')]
    if [len(v) for v in values[:4]]!=[16,12,32,32]:raise ValueError('Invalid lengths')
    if len(values[4])!=(16 if request['op']=='decrypt' else 0):raise ValueError('Invalid tag')
    return values


class ModelBackend:
    """Explicit software test double on the HPS side; never labelled FPGA."""
    def __init__(self):
        root=Path(__file__).resolve().parents[2]/'AES_GCM'
        sys.path.insert(0,str(root))
        from python_model.aes_gcm import encrypt,decrypt
        self.encrypt,self.decrypt=encrypt,decrypt

    def execute(self,request):
        key,iv,aad,data,tag=validate(request)
        if request['op']=='encrypt':out,tag=self.encrypt(key,iv,data,aad)
        else:out=self.decrypt(key,iv,data,aad,tag)
        return dict(version=1,status='ok',backend='model',auth_ok=out is not None,
                    data=out.hex() if out is not None else '',tag=tag.hex())


class CommandBackend:
    """HPS adapter executable: one JSON request/response on stdin/stdout."""
    def __init__(self,executable):
        self.executable=str(Path(executable).resolve())
        if not Path(self.executable).is_file():raise ValueError('Adapter executable missing')

    def execute(self,request):
        validate(request)
        # No shell; key supplied on stdin, never command line or diagnostic log.
        result=subprocess.run([self.executable],input=json.dumps(request),
                              universal_newlines=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5,check=True)
        if len(result.stdout)>rpc.MAX_RPC:raise ValueError('Adapter output too long')
        value=json.loads(result.stdout)
        if value.get('backend')!='fpga':raise ValueError('Wrong adapter backend')
        if value.get('auth_ok') is not True:value['data']=''
        return value


class Server(socketserver.TCPServer):
    allow_reuse_address=True
    def __init__(self,address,backend):
        self.backend=backend
        super().__init__(address,Handler)


class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.settimeout(5)
        try:
            response=self.server.backend.execute(rpc.read(self.request))
        except Exception:
            response=dict(version=1,status='error')  # Do not leak key/input data.
        try:rpc.write(self.request,response)
        except OSError:pass


def main():
    p=argparse.ArgumentParser()
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--model',action='store_true')
    g.add_argument('--fpga-command',help='Executable bridge adapter, e.g. /home/root/fpga_adapter.py')
    p.add_argument('--port',type=int,default=8765)
    args=p.parse_args()
    backend=ModelBackend() if args.model else CommandBackend(args.fpga_command)
    print('HPS service backend='+('MODEL (simulation only)' if args.model else 'FPGA adapter'))
    server=Server(('127.0.0.1',args.port),backend)
    try:server.serve_forever()
    finally:server.server_close()


if __name__=='__main__':main()
