"""App-owned SSH tunnels to the DE10 HPS AES-GCM service. Never falls back to software.

fpga.used_by = "station" (current): laptop 127.0.0.1:<station.hps_port> -> DE10 127.0.0.1:8765,
used by the station agent on this laptop. The car encrypts in Python on the Pi.
fpga.used_by = "car" (previous): the same tunnel continued to the Pi through a reverse tunnel.
"""
import json
from pathlib import Path
import socket
import subprocess
import time
from pairing import pi_options


class FpgaLink:
    def __init__(self):
        self.processes = []

    def stop(self):
        for process in reversed(self.processes):
            if process.poll() is None:
                process.terminate()
            try:
                process.communicate(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill(); process.communicate()
        self.processes = []

    def alive(self):
        return bool(self.processes) and all(p.poll() is None for p in self.processes)

    def start(self, cfg):
        if cfg['fpga'].get('used_by','car')=='station':
            return self.start_station(cfg)
        from v2x import rpc
        self.stop()
        host = cfg['fpga']['ssh_host']
        pi = cfg['ssh_host']
        for name in (host, pi):
            if name.startswith('-') or any(c.isspace() for c in name):
                raise ValueError('Invalid SSH host')
        remote_port = int(cfg['agent']['hps_port'])
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', 0)); local_port = probe.getsockname()[1]
        options = ['-o','BatchMode=yes','-o','ConnectTimeout=5',
                   '-o','ExitOnForwardFailure=yes','-o','ServerAliveInterval=2',
                   '-o','ServerAliveCountMax=2']
        commands = [
            ['ssh','-N']+options+['-L','127.0.0.1:%d:127.0.0.1:8765'%local_port,host],
            ['ssh','-N']+options+pi_options(cfg)+['-R','127.0.0.1:%d:127.0.0.1:%d'%(remote_port,local_port),pi]]
        try:
            for command in commands:
                self.processes.append(subprocess.Popen(command,stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)))
            # Check from the Pi, proving both tunnels, service and physical FPGA.
            case=json.loads((Path(__file__).resolve().parent.parent/'DE10/aes_gcm_hps/software/hardware_cases.json').read_text())[0]
            code=('import sys,json,socket; sys.path.insert(0,'+repr(cfg['remote_directory'])+'); '
                  'from v2x import rpc; c=json.loads('+repr(json.dumps(case))+'); '
                  's=socket.create_connection(("127.0.0.1",'+str(remote_port)+'),5); '
                  's.settimeout(5); rpc.write(s,c["request"]); v=rpc.read(s); s.close(); '
                  'assert v.get("backend")=="fpga" and v.get("auth_ok")==c["auth_ok"] '
                  'and v.get("data")==c["expected"] and v.get("tag")==c["expected_tag"]; '
                  'print("FPGA_READY")')
            import shlex
            for attempt in range(5):
                if not self.alive():
                    raise RuntimeError('FPGA SSH tunnel failed; check DE10 Ethernet and Pi connection')
                result=subprocess.run(['ssh']+options+pi_options(cfg)+[pi,shlex.quote(cfg['remote_python'])+' -'],
                    input=code,text=True,capture_output=True,timeout=12)
                if result.returncode==0 and 'FPGA_READY' in result.stdout:return
                time.sleep(.3)
            raise RuntimeError('FPGA hardware check failed. Check AES image, HPS service and Ethernet; no software fallback.')
        except Exception:
            self.stop()
            raise

    def start_station(self, cfg):
        """Laptop-only tunnel for the station, checked with a known hardware case."""
        from v2x import rpc
        self.stop()
        host = cfg['fpga']['ssh_host']
        if host.startswith('-') or any(c.isspace() for c in host):
            raise ValueError('Invalid SSH host')
        local_port = int(cfg['station']['hps_port'])
        options = ['-o','BatchMode=yes','-o','ConnectTimeout=5',
                   '-o','ExitOnForwardFailure=yes','-o','ServerAliveInterval=2',
                   '-o','ServerAliveCountMax=2']
        command = ['ssh','-N']+options+['-L','127.0.0.1:%d:127.0.0.1:8765'%local_port,host]
        try:
            self.processes.append(subprocess.Popen(command,stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)))
            case=json.loads((Path(__file__).resolve().parent.parent/'DE10/aes_gcm_hps/software/hardware_cases.json').read_text())[0]
            for attempt in range(10):
                if not self.alive():
                    raise RuntimeError('FPGA SSH tunnel failed; check DE10 Ethernet and the HPS service')
                try:
                    with socket.create_connection(('127.0.0.1',local_port),5) as sock:
                        sock.settimeout(5);rpc.write(sock,case['request']);v=rpc.read(sock)
                    if (v.get('backend')=='fpga' and v.get('auth_ok')==case['auth_ok']
                            and v.get('data')==case['expected'] and v.get('tag')==case['expected_tag']):
                        return
                except OSError:
                    pass
                time.sleep(.5)
            raise RuntimeError('FPGA hardware check failed. Check AES image, HPS service and Ethernet; no software fallback.')
        except Exception:
            self.stop()
            raise
