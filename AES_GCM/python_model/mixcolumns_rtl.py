from .field8 import MUL2, MUL3

def mix_columns(state):
    new = [0] * 16
    for c in range(4):
        i=4*c; a,b,c1,d=state[i:i+4]
        new[i:i+4]=[MUL2[a]^MUL3[b]^c1^d, a^MUL2[b]^MUL3[c1]^d,
                    a^b^MUL2[c1]^MUL3[d], MUL3[a]^b^c1^MUL2[d]]
    return new

