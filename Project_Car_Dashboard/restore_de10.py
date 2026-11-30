"""Bring the DE10 back after a reboot/power cycle: AES FPGA image, HPS crypto service, Ethernet address.

The board boots the original demo image by default, so after every reboot the dashboard shows
"FPGA SSH tunnel failed". Run this (restore_de10.cmd), then press Reconnect in the app.
Log: results/restore_de10.txt. Nothing on the SD card is changed.
"""
import time
from pathlib import Path

import serial

LOG=(Path(__file__).resolve().parent/'results'/'restore_de10.txt').open('wb',buffering=0)
SERVICE=('cd /home/root/project_crypto; nohup python3 -m v2x.hps_service '
         '--fpga-command /home/root/fpga_adapter.py >/tmp/orange-hps-service.log 2>&1 &')

with serial.Serial('COM5',115200,timeout=.1) as s:
    def read_until(tokens,seconds):
        out=b'';end=time.monotonic()+seconds
        while time.monotonic()<end:
            chunk=s.read(4096);LOG.write(chunk);out+=chunk
            for t in tokens:
                if t in out:return t,out
        raise RuntimeError('Timeout waiting for %r: %r'%(tokens,out[-800:]))
    def login():
        s.write(b'root\r')
        t,_=read_until([b'Password:',b'root@DE10-Standard:'],20)
        if t==b'Password:':s.write(b'\r');read_until([b'root@DE10-Standard:'],30)
    def shell(cmd,seconds=3):
        s.write(cmd.encode()+b'\r');out=b'';end=time.monotonic()+seconds
        while time.monotonic()<end:
            chunk=s.read(4096);LOG.write(chunk);out+=chunk
        text=out.decode(errors='replace');print(text.strip()[-600:],flush=True);return text
    def uboot(cmd):
        s.write(cmd.encode()+b'\r');_,out=read_until([b'SOCFPGA_CYCLONE5 #'],25)
        if any(x in out.lower() for x in (b'error',b'failed',b'not found')):raise RuntimeError('U-Boot: '+cmd)
        return out

    print('1/4 Logging in and rebooting into U-Boot...',flush=True)
    # Just powered on: catch U-Boot directly. Already running: log in and reboot.
    s.write(b'\r');t,_=read_until([b'Hit any key to stop autoboot',b'login:',b'root@DE10-Standard:'],150)
    if t==b'login:':login()
    if t!=b'Hit any key to stop autoboot':
        s.write(b'sync; reboot\r');read_until([b'Hit any key to stop autoboot'],120)
    s.write(b' ')
    read_until([b'SOCFPGA_CYCLONE5 #'],15)
    print('2/4 Loading kernel, then AES FPGA image...',flush=True)
    # Read everything from the SD card BEFORE programming the FPGA: on a cold power-on
    # U-Boot froze in mmcload after the bridges were enabled (14 Nov).
    uboot('setenv fdtimage bridge_test.dtb');uboot('run mmcload')
    uboot('fatload mmc 0:1 0x2000000 aes_hps.rbf');uboot('fpga load 0 0x2000000 $filesize')
    uboot('run bridge_enable_handoff')
    if b'ae5c0001' not in uboot('md.l 0xff210000 1').lower():raise RuntimeError('Wrong AES peripheral ID')
    print('3/4 Booting Ubuntu...',flush=True)
    s.write(b'run mmcboot\r');read_until([b'DE10-Standard login:'],150);time.sleep(2);login()
    print('4/4 Starting crypto service and Ethernet address...',flush=True)
    shell(SERVICE)
    shell('nmcli device set eth0 managed no; sleep 2; ip addr flush dev eth0; ip addr add 169.254.152.241/16 dev eth0',6)
    shell('ip -br addr show eth0; ss -ltn | grep 8765; ping -c 2 -W 2 169.254.152.240',8)
print('DONE - now press Reconnect in the dashboard.')
