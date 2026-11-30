"""Counter feedback: advance only the low 32 bits of J0/counter."""
from .gcm_pkg import inc32

class Counter:
    def __init__(self, j0):
        self.value = inc32(j0)

    def advance(self):
        self.value = inc32(self.value)
