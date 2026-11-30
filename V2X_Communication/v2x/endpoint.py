"""Pi/station application: authenticated messages, no local crypto implementation."""
from .protocol import (header,iv_for,encode_payload,decode_payload,parse_header,
                       split_frame,now_ms)


class Endpoint:
    def __init__(self,node_id,peer_id,key_id,key,state,crypto):
        self.node_id,self.peer_id,self.key_id=node_id,peer_id,key_id
        self.key,self.state,self.crypto=key,state,crypto
        header(1,key_id,node_id,peer_id,1,0)
        if len(key)!=16:raise ValueError('16-byte key required')

    def seal(self,kind,value,timestamp_ms=None):
        plain=encode_payload(value)
        decode_payload(plain,kind)
        seq=self.state.reserve(self.key,self.node_id)
        aad=header(kind,self.key_id,self.node_id,self.peer_id,seq,
                   now_ms() if timestamp_ms is None else timestamp_ms)
        cipher,tag=self.crypto.encrypt(self.key,iv_for(aad),aad,plain)
        if len(cipher)!=32 or len(tag)!=16:raise ValueError('Invalid crypto response')
        return aad+cipher+tag

    def open(self,frame,clock_ms=None):
        aad,cipher,tag=split_frame(frame)
        h=parse_header(aad)
        if (h['receiver'],h['sender'],h['key_id'])!=(self.node_id,self.peer_id,self.key_id):
            raise ValueError('Unexpected recipient, sender or key ID')
        plain=self.crypto.decrypt(self.key,iv_for(aad),aad,cipher,tag)
        if plain is None:raise ValueError('Authentication failed')
        value=decode_payload(plain,h['kind'])
        age=(now_ms() if clock_ms is None else clock_ms)-h['timestamp_ms']
        if not -1000<=age<=5000:raise ValueError('Stale message or unsynchronized clock')
        self.state.accept(self.key,h['sender'],h['sequence'])
        return dict(header=h,payload=value)
