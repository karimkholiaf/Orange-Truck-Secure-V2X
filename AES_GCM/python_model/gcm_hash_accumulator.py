"""GHASH feedback register around the separate GF(2^128) multiplier."""
from .gf128_mul import gf128_mul

class GHASH:
    def __init__(self, h):
        self.h = h
        self.value = 0

    def update(self, block):
        if not 0 < len(block) <= 16:
            raise ValueError('GHASH input must contain 1 to 16 bytes')
        padded = block.ljust(16, b'\x00')
        self.value = gf128_mul(self.value ^ int.from_bytes(padded, 'big'), self.h)

    def length_block(self, aad_bytes, text_bytes):
        self.update((aad_bytes * 8).to_bytes(8, 'big') + (text_bytes * 8).to_bytes(8, 'big'))
