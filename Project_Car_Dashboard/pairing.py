"""Automatic enrollment using a private, out-of-repository pairing bundle."""
import json
import os
from pathlib import Path
import ssl
import subprocess
from urllib.request import Request, build_opener, ProxyHandler, HTTPSHandler


def private_directory():
    base = Path(os.environ['LOCALAPPDATA']) if os.name == 'nt' else Path.home() / '.config'
    return base / 'OrangeTruck'


def pi_options(config):
    return config.get('_pi_ssh_options', [])


def ensure_paired(config, report=lambda message: None):
    bundle = Path(os.environ.get('ORANGE_TRUCK_PAIRING_FILE', str(private_directory() / 'pairing.json')))
    if not bundle.exists():
        return  # Preserve existing SSH configuration on already-working laptops.
    data = json.loads(bundle.read_text(encoding='utf-8'))
    host, user = data['host'], data['user']
    if any(not isinstance(v, str) or not v or any(ch not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-_' for ch in v) for v in (host, user)):
        raise ValueError('Invalid pairing host or user')
    directory = private_directory(); directory.mkdir(parents=True, exist_ok=True)
    key = directory / 'pi_ed25519'
    if not key.exists():
        report('Creating this laptop’s SSH identity...')
        subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', str(key)], check=True, capture_output=True, timeout=20)
    # Trust this exact host key, obtained via the original trusted SSH session.
    known = directory / 'pi_known_hosts'
    known.write_text(host + ' ' + data['ssh_host_key'].strip() + '\n', encoding='utf-8')
    options = ['-i', str(key), '-o', 'IdentitiesOnly=yes', '-o', 'StrictHostKeyChecking=yes',
               '-o', 'UserKnownHostsFile=' + str(known)]
    target = user + '@' + host
    command = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=5'] + options + [target, 'true']
    result = subprocess.run(command, capture_output=True, timeout=10)
    if result.returncode:
        report('Authorizing this laptop with the Pi pairing service...')
        context = ssl.create_default_context(cadata=data['certificate'])
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        public = ' '.join(key.with_suffix('.pub').read_text().split()[:2])
        request = Request('https://' + host + ':18770/pair',
                          data=json.dumps({'public_key': public}).encode(),
                          headers={'Authorization': 'Bearer ' + data['token'], 'Content-Type': 'application/json'})
        opener = build_opener(ProxyHandler({}), HTTPSHandler(context=context))
        try:
            with opener.open(request, timeout=8) as response:
                if json.load(response).get('paired') is not True:
                    raise ValueError('Pairing refused')
        except Exception:
            raise RuntimeError('Pi pairing failed. Check Pi power/network and the private pairing file; no credentials were changed.') from None
        result = subprocess.run(command, capture_output=True, timeout=10)
        if result.returncode:
            raise RuntimeError('Pi enrollment completed, but pinned SSH login failed. Check the Pi SSH configuration.')
        report('Laptop authorized. SSH connection verified; motors remain stopped.')
    config['ssh_host'] = target
    config['_pi_ssh_options'] = options
