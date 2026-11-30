"""Functional scheduler matching the hardware phases (not a clock simulator)."""
from .aes128_struct import encrypt_block
from .gcm_pkg import validate, blocks
from .gcm_context import Context
from .gcm_counter import Counter
from .gcm_payload import transform
from .gcm_hash_accumulator import GHASH
from .gcm_output_buffer import OutputBuffer
from .gcm_tag import generate, accepted

def execute(key, iv, data, aad=b'', expected_tag=None, trace=None):
    decrypt = expected_tag is not None
    validate(key, iv, data, aad)
    if decrypt and len(expected_tag) != 16:
        raise ValueError('Requires a 16-byte authentication tag')
    context = Context.create(key, iv)
    counter = Counter(context.j0)
    hasher = GHASH(context.h)
    buffer = OutputBuffer()
    def record(phase, **values):
        if trace is not None:
            trace.append(dict(phase=phase, **values))
    record('setup', j0=context.j0.hex(), h=f'{context.h:032x}', mask=context.mask.hex())
    for block in blocks(aad):
        hasher.update(block)
        record('aad_hash', digest=f'{hasher.value:032x}')
    for block in blocks(data):
        stream = encrypt_block(counter.value, context.key)
        output, cipher = transform(block, stream, decrypt)
        buffer.write(output)
        hasher.update(cipher)
        record('payload', counter=counter.value.hex(), keystream=stream.hex(),
               ciphertext=cipher.hex(), digest=f'{hasher.value:032x}')
        counter.advance()
    hasher.length_block(len(aad), len(data))
    tag = generate(context.mask, hasher.value)
    ok = accepted(tag, expected_tag, decrypt)
    record('verify', tag=tag.hex(), accepted=ok)
    return buffer.release(ok), tag
