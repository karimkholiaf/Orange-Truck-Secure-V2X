R_POLY = 0xE1 << 120

def gf128_mul(x, y):
    """Multiply two 128-bit integers in GCM's GF(2^128) (NIST SP 800-38D)."""
    z = 0
    v = y
    for i in range(128):
        if (x >> (127 - i)) & 1:        # bit i of x, MSB first
            z ^= v
        if v & 1:
            v = (v >> 1) ^ R_POLY
        else:
            v >>= 1
    return z
