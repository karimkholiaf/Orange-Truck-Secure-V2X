"""Public API for the redesign's functional module model."""
from .gcm_scheduler import execute

def encrypt(key, iv, plaintext, aad=b'', trace=None):
    return execute(key, iv, plaintext, aad, trace=trace)

def decrypt(key, iv, ciphertext, aad, tag, trace=None):
    output, _ = execute(key, iv, ciphertext, aad, expected_tag=tag, trace=trace)
    return output
