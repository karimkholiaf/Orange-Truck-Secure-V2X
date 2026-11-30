"""Explicit UNAUTHENTICATED telemetry, distinct kinds from secure V2X1 frames.

The ESP bridge forwards the same 80-byte envelope. Bit 7 of kind marks plaintext;
key ID is zero, the last 16 bytes are reserved zeros, NOT an authentication tag.
Never feeds the AES replay database, never issues vehicle control commands.
"""
import secrets
from .protocol import HEADER, MAGIC, header, encode_payload, decode_payload, now_ms


def split_plain(frame):
    if len(frame)!=80:raise ValueError('Plain frame must be 80 bytes')
    magic,version,kind,key,sender,receiver,seq,stamp=HEADER.unpack(frame[:32])
    if magic!=MAGIC or version!=1 or kind not in (129,130,131,132,133) or key!=0 or frame[64:]!=bytes(16):
        raise ValueError('Invalid unencrypted envelope')
    header(kind&127,0,sender,receiver,seq,stamp)
    return dict(kind=kind&127,key_id=0,sender=sender,receiver=receiver,sequence=seq,timestamp_ms=stamp)


class PlainEndpoint:
    def __init__(self,node,peer):
        self.node_id,self.peer=node,peer
        self.sequence=secrets.randbits(48)
        self.seen=set()

    def seal(self,kind,value,timestamp_ms=None):
        self.sequence+=1
        raw=bytearray(header(kind,0,self.node_id,self.peer,self.sequence,now_ms() if timestamp_ms is None else timestamp_ms))
        raw[5]|=128
        return bytes(raw)+encode_payload(value)+bytes(16)

    def open(self,frame,clock_ms=None):
        h=split_plain(frame)
        if h['sender']!=self.peer or h['receiver']!=self.node_id:raise ValueError('Unexpected endpoint')
        if abs((now_ms() if clock_ms is None else clock_ms)-h['timestamp_ms'])>10000:raise ValueError('Expired plain telemetry')
        # Duplicate suppression only, NOT authenticated replay protection.
        if h['sequence'] in self.seen:raise ValueError('Duplicate plain telemetry')
        value=decode_payload(frame[32:64],h['kind'])
        if len(self.seen)>=1024:self.seen.clear()
        self.seen.add(h['sequence'])
        return dict(header=h,payload=value)
