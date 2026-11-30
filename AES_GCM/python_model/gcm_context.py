"""Transaction setup corresponding to gcm_context.vhd and shared AES service."""
from dataclasses import dataclass
from .aes128_struct import encrypt_block

@dataclass(frozen=True)
class Context:
    key: bytes
    j0: bytes
    h: int
    mask: bytes

    @classmethod
    def create(cls, key, iv):
        j0 = bytes(iv) + bytes.fromhex('00000001')
        return cls(bytes(key), j0, int.from_bytes(encrypt_block(bytes(16), key), 'big'), encrypt_block(j0, key))
