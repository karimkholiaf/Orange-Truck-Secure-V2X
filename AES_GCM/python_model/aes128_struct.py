from functools import lru_cache
from .reg_rtl import Register128
from .sub_byte_behavioral import sub_bytes
from .shift_rows_behavioral import shift_rows
from .mixcolumns_rtl import mix_columns
from .add_round_key_behavioral import add_round_key
from .key_expansion_rtl import key_expansion
from .aes_control_fsm import round_schedule

@lru_cache(maxsize=128)
def expanded_key(key): return tuple(tuple(r) for r in key_expansion(key))

def encrypt_block(block, key, trace=None):
    keys=expanded_key(bytes(key)); register=Register128();state=list(register.load(block))
    operations={'sub_bytes':sub_bytes,'shift_rows':shift_rows,'mix_columns':mix_columns}
    for round_no,steps in round_schedule():
        for step in steps:
            state=add_round_key(state,keys[round_no]) if step=='add_round_key' else operations[step](state)
            if trace is not None: trace.append({'round':round_no,'step':step,'state':bytes(state).hex()})
    return bytes(state)

