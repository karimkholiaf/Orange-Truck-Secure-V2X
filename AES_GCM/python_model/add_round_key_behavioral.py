def add_round_key(state, rk):
    return [s ^ k for s, k in zip(state, rk)]
