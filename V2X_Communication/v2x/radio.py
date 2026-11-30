"""Binary-safe host/ESP framing. Hex is used ONLY on USB, not on air."""
import time
from .protocol import FRAME_SIZE,split_frame
from .plaintext import split_plain


def validate_transport(frame):
    if len(frame)==80 and frame[5]&128:split_plain(frame)
    else:split_frame(frame)


def tx_line(frame):
    validate_transport(frame)
    return b'TX '+frame.hex().encode('ascii')+b'\n'


class LineDecoder:
    def __init__(self):
        self.buffer=bytearray();self.overflow=False

    def feed(self,chunk):
        lines=[]
        for byte in chunk:
            if byte==10:
                if not self.overflow:lines.append(bytes(self.buffer).rstrip(b'\r'))
                self.buffer.clear();self.overflow=False
            elif not self.overflow:
                if len(self.buffer)>=240:self.overflow=True;self.buffer.clear()
                else:self.buffer.append(byte)
        return lines


def rx_line(line):
    parts=line.split(b' ')
    if len(parts)!=3 or parts[0]!=b'RX' or len(parts[1])!=12 or len(parts[2])!=160:
        raise ValueError('Invalid RX line')
    bytes.fromhex(parts[1].decode('ascii'))
    frame=bytes.fromhex(parts[2].decode('ascii'))
    validate_transport(frame)
    return frame


class EspSerial:
    def __init__(self,port):
        import serial
        self.serial=serial.Serial(port,115200,timeout=.1,write_timeout=2)
        self.decoder=LineDecoder()
        # Opening USB often resets ESP32. Wait for its actual ready record.
        deadline=time.monotonic()+8
        while time.monotonic()<deadline:
            for line in self.decoder.feed(self.serial.read(256)):
                if line.startswith(b'READY '):return
        # Board may already be running without a DTR reset.
        self.serial.write(b'PING\n')
        deadline=time.monotonic()+2
        while time.monotonic()<deadline:
            if any(x.startswith(b'READY ') for x in self.decoder.feed(self.serial.read(256))):return
        self.serial.close()
        raise TimeoutError('ESP bridge did not respond')

    def send(self,frame):
        self.serial.write(tx_line(frame));self.serial.flush()

    def poll(self):
        frames=[];events=[]
        for line in self.decoder.feed(self.serial.read(256)):
            if line.startswith(b'RX '):
                try:frames.append(rx_line(line))
                except (ValueError,UnicodeError):events.append('Malformed ESP RX line rejected')
            else:events.append(line.decode('ascii',errors='replace'))
        return frames,events

    def close(self):self.serial.close()
