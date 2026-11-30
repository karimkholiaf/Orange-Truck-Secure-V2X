"""Bounded length-prefixed JSON over loopback TCP / SSH tunnel."""
import json
import socket
import struct

MAX_RPC=2048


def exact(sock,n):
    result=bytearray()
    while len(result)<n:
        chunk=sock.recv(n-len(result))
        if not chunk:raise ConnectionError('Truncated RPC')
        result.extend(chunk)
    return bytes(result)


def read(sock):
    size=struct.unpack('!I',exact(sock,4))[0]
    if not 0<size<=MAX_RPC:raise ValueError('Invalid RPC length')
    value=json.loads(exact(sock,size).decode('ascii'))
    if not isinstance(value,dict):raise ValueError('RPC must be an object')
    return value


def write(sock,value):
    raw=json.dumps(value,separators=(',',':')).encode('ascii')
    if len(raw)>MAX_RPC:raise ValueError('RPC too long')
    sock.sendall(struct.pack('!I',len(raw))+raw)


class HpsClient:
    def __init__(self,port=8765,allow_model=False,timeout=5):
        self.port,self.allow_model,self.timeout=port,allow_model,timeout

    def request(self,op,key,iv,aad,data,tag=b''):
        request=dict(version=1,op=op,key=key.hex(),iv=iv.hex(),aad=aad.hex(),data=data.hex(),tag=tag.hex())
        with socket.create_connection(('127.0.0.1',self.port),self.timeout) as sock:
            sock.settimeout(self.timeout)
            write(sock,request);response=read(sock)
        if response.get('version')!=1 or response.get('status')!='ok':
            raise ValueError('HPS rejected request')
        backend=response.get('backend')
        if backend!='fpga' and not (self.allow_model and backend=='model'):
            raise ValueError('FPGA required; model backend is not permitted')
        if type(response.get('auth_ok')) is not bool:raise ValueError('Invalid auth status')
        if not response['auth_ok']:raise ValueError('Authentication failed')
        output=bytes.fromhex(response['data']);tag_out=bytes.fromhex(response['tag'])
        if len(output)!=len(data) or len(tag_out)!=16:raise ValueError('Invalid HPS output length')
        return output,tag_out

    def encrypt(self,key,iv,aad,data):
        return self.request('encrypt',key,iv,aad,data)

    def decrypt(self,key,iv,aad,data,tag):
        return self.request('decrypt',key,iv,aad,data,tag)[0]
