"""Hold transformed data until authentication allows release."""
class OutputBuffer:
    def __init__(self):
        self._pending = bytearray()

    def write(self, block):
        self._pending.extend(block)

    def release(self, accepted):
        return bytes(self._pending) if accepted else None
