def shift_rows(state):
    new = [0] * 16
    for r in range(4):
        for c in range(4):
            new[r + 4 * c] = state[r + 4 * ((c + r) % 4)]
    return new
