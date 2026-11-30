"""Pi-only HTTPS enrollment service; runs as the SSH account, never as root."""
import base64
import collections
import fcntl
import hmac
import json
import os
from pathlib import Path
import ssl
import struct
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def canonical_key(value):
    parts = value.strip().split()
    if len(parts) != 2 or parts[0] != 'ssh-ed25519':
        raise ValueError('Only an unadorned Ed25519 public key is accepted')
    raw = base64.b64decode(parts[1], validate=True)
    prefix = struct.pack('>I', 11) + b'ssh-ed25519' + struct.pack('>I', 32)
    if len(raw) != len(prefix) + 32 or not raw.startswith(prefix):
        raise ValueError('Invalid Ed25519 public key')
    return 'ssh-ed25519 ' + base64.b64encode(raw).decode()


def authorize(home, value):
    key = canonical_key(value)
    directory = Path(home) / '.ssh'
    directory.mkdir(mode=0o700, exist_ok=True)
    os.chmod(directory, 0o700)
    target = directory / 'authorized_keys'
    fd = os.open(target, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'r+', encoding='utf-8') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        os.fchmod(stream.fileno(), 0o600)
        existing = stream.read()
        if any(line.split()[:2] == key.split() for line in existing.splitlines()):
            return
        stream.seek(0, 2)
        stream.write(('\n' if existing and not existing.endswith('\n') else '') + key + ' orange-truck-paired\n')
        stream.flush()
        os.fsync(stream.fileno())


def serve(directory):
    directory = Path(directory)
    process_lock = (directory / 'running.lock').open('a')
    try:
        fcntl.flock(process_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return
    config = json.loads((directory / 'service.json').read_text())
    token = config['token']
    if len(token) < 40:
        raise ValueError('Pairing token is too short')
    attempts = collections.deque()
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass  # Never log request headers or credentials.

        def do_POST(self):
            with lock:
                now = time.monotonic()
                while attempts and attempts[0] < now - 60:
                    attempts.popleft()
                if len(attempts) >= 30:
                    self.send_error(429); return
                attempts.append(now)
            if self.path != '/pair':
                self.send_error(404); return
            supplied = self.headers.get('Authorization', '')
            if not hmac.compare_digest(supplied, 'Bearer ' + token):
                self.send_error(403); return
            try:
                size = int(self.headers.get('Content-Length', '0'))
                if not 0 < size <= 2048:
                    raise ValueError('Invalid length')
                self.connection.settimeout(5)
                data = json.loads(self.rfile.read(size))
                authorize(Path.home(), data['public_key'])
            except (ValueError, KeyError, TypeError):
                self.send_error(400); return
            body = b'{"paired":true}'
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers(); self.wfile.write(body)

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(directory / 'certificate.pem', directory / 'certificate.key')
    server = ThreadingHTTPServer(('0.0.0.0', 18770), Handler)
    server.socket = context.wrap_socket(server.socket, server_side=True)
    server.serve_forever()


if __name__ == '__main__':
    serve(Path.home() / '.config/orange-truck-pairing')
