from .field8 import SBOX, xtime

def hx(b): return bytes(b).hex().upper()

def key_expansion(key, trace=False):
    """
    Expand the cipher key into (Nr+1) round keys.
    With trace=True every word w[i] is printed together with the sub-steps
    RotWord / SubWord / Rcon / XOR that produced it.
    """
    if len(key) != 16:
        raise ValueError("AES-128 requires exactly 16 key bytes.")
    nk = 4
    nr = 10
    w = [list(key[4 * i:4 * i + 4]) for i in range(nk)]
    if trace:
        print(f"  Key = {hx(key)}  ->  Nk = {nk} words, Nr = {nr} rounds, "
              f"{4 * (nr + 1)} words in total")
        print(f"  The first {nk} words are copied straight from the key:")
        for i in range(nk):
            print(f"    w[{i:2d}] = {hx(w[i])}")
        print()
    rcon = 1
    for i in range(nk, 4 * (nr + 1)):
        temp = w[i - 1][:]
        if trace:
            print(f"  --- w[{i}]  (round key {i // 4}, word {i % 4}) ---")
            print(f"    previous word  w[{i - 1}]          = {hx(temp)}")
        if i % nk == 0:
            if trace:
                print(f"    i = {i} is a multiple of Nk={nk}  ->  apply the g() function:")
            temp = temp[1:] + temp[:1]                  # RotWord
            if trace:
                print(f"    RotWord                      = {hx(temp)}")
            temp = [SBOX[t] for t in temp]              # SubWord
            if trace:
                print(f"    SubWord (S-box each byte)    = {hx(temp)}")
            if trace:
                print(f"    Rcon[{i // nk}]                      = {rcon:02X}000000")
            temp[0] ^= rcon                             # Rcon
            if trace:
                print(f"    SubWord XOR Rcon             = {hx(temp)}")
            rcon = xtime(rcon)
        elif trace:
            print(f"    no transformation needed (copied as is)")
        new_word = [w[i - nk][j] ^ temp[j] for j in range(4)]
        if trace:
            print(f"    w[{i - nk}] (Nk words back)        = {hx(w[i - nk])}")
            print(f"    w[{i - nk}] XOR temp             = {hx(new_word)}   <- w[{i}]")
        w.append(new_word)
        if trace and i % 4 == 3:
            rk = [b for word in w[i - 3:i + 1] for b in word]
            print(f"  >>> Round key {i // 4} = w[{i - 3}..{i}] = {hx(rk)}\n")
    round_keys = []
    for r in range(nr + 1):
        rk = []
        for c in range(4):
            rk += w[4 * r + c]
        round_keys.append(rk)
    return round_keys
