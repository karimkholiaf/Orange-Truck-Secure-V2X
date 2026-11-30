"""Payload XOR and selection of the ciphertext sent into GHASH."""
from .gcm_pkg import xor_bytes

def transform(data, keystream, decrypt=False):
    output = xor_bytes(data, keystream[:len(data)])
    ciphertext = data if decrypt else output
    return output, ciphertext
