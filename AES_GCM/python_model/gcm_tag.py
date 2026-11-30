"""Tag-mask XOR and constant-time software tag comparison."""
import hmac
from .gcm_pkg import xor_bytes

def generate(mask, digest):
    return xor_bytes(mask, digest.to_bytes(16, 'big'))

def accepted(computed, expected, decrypt):
    return not decrypt or hmac.compare_digest(computed, expected)
