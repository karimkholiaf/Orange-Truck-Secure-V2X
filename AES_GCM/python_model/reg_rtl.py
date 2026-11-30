"""Functional model of the 128-bit input/state register (not clock timed)."""
class Register128:
    def __init__(self): self.value = bytes(16)
    def reset(self): self.value = bytes(16)
    def load(self, value):
        if len(value) != 16: raise ValueError('128-bit register requires 16 bytes')
        self.value = bytes(value)
        return self.value

