MAX_BYTES=4096

def xor_bytes(a,b): return bytes(x^y for x,y in zip(a,b))

def inc32(block):
    return block[:12]+((int.from_bytes(block[12:],'big')+1)&0xffffffff).to_bytes(4,'big')

def blocks(data):
    for i in range(0,len(data),16):yield data[i:i+16]

def validate(key,iv,payload,aad):
    if len(key)!=16 or len(iv)!=12:raise ValueError('Requires 16-byte key and 12-byte IV')
    if len(payload)>MAX_BYTES or len(aad)>MAX_BYTES:raise ValueError('Payload/AAD exceeds 4096-byte profile')

