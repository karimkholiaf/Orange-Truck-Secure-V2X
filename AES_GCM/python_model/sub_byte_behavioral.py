from .field8 import SBOX

def sub_bytes(state):
    return [SBOX[b] for b in state]
