"""Explicit NEW pair provisioning. Never reset state under an existing key."""
import argparse
import secrets
from pathlib import Path
from .state import State


def main():
    p=argparse.ArgumentParser()
    p.add_argument('directory',type=Path,help='New private directory for a NEW pair key')
    args=p.parse_args()
    args.directory.mkdir(mode=0o700,parents=False,exist_ok=False)
    key=args.directory/'pair.key'
    with key.open('x') as f:f.write(secrets.token_hex(16)+'\n')
    key.chmod(0o600)
    for name in ('car.sqlite','station.sqlite'):
        state=State.initialize(args.directory/name);state.close()
        (args.directory/name).chmod(0o600)
    print('NEW key and two NEW state files created. Copy securely to the two endpoints; never clone a transmitting node.')


if __name__=='__main__':main()
