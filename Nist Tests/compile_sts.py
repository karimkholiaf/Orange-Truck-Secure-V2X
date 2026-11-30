from pathlib import Path
import subprocess,shutil
R=Path(__file__).resolve().parent                        # Grad2/Nist Tests (nist, results, sources)
VHDL=R.parent/'zArchive'/'FPGA old versions'/'AES GCM'/'tb'/'thesis_tests'   # VHDL tests and their logs
n=R/'nist/sts-2.1.2/sts-2.1.2';shutil.copyfile(R/'results/nist_ciphertext.bin',n/'data/itida.bin');w='/mnt/c/'+n.as_posix()[3:]
r=subprocess.run(['wsl','-d','Ubuntu','--cd',w,'--','make','CC=gcc -std=gnu89 -fcommon -O2'],capture_output=True,text=True)
(R/'results/nist_build.log').write_text(r.stdout+r.stderr,encoding='utf-8');print(r.returncode,(r.stdout+r.stderr)[-2000:])
