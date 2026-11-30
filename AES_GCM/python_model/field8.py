def xtime(a):
    """Multiply by x (i.e. by 2) in GF(2^8)."""
    a <<= 1
    if a & 0x100:
        a ^= 0x11B
    return a & 0xFF

def gf8_mul(a, b):
    """Multiply two bytes in GF(2^8) (shift-and-add)."""
    result = 0
    while b:
        if b & 1:
            result ^= a
        a = xtime(a)
        b >>= 1
    return result

def gf8_inverse(a):
    """Multiplicative inverse in GF(2^8); 0 maps to 0 (brute force)."""
    if a == 0:
        return 0
    for b in range(1, 256):
        if gf8_mul(a, b) == 1:
            return b
    raise ValueError("no inverse")

def rotl8(x, n):
    return ((x << n) | (x >> (8 - n))) & 0xFF

def build_sbox():
    """S-box = affine transform of the GF(2^8) inverse."""
    sbox = []
    for a in range(256):
        b = gf8_inverse(a)
        s = b ^ rotl8(b, 1) ^ rotl8(b, 2) ^ rotl8(b, 3) ^ rotl8(b, 4) ^ 0x63
        sbox.append(s)
    return sbox

SBOX = tuple(build_sbox())
MUL2 = tuple(xtime(x) for x in range(256))
MUL3 = tuple(MUL2[x] ^ x for x in range(256))
