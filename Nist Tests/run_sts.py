from pathlib import Path
import subprocess
R=Path(__file__).resolve().parent                        # Grad2/Nist Tests (nist, results, sources)
VHDL=R.parent/'zArchive'/'FPGA old versions'/'AES GCM'/'tb'/'thesis_tests'   # VHDL tests and their logs
r=R;n=r/'nist/sts-2.1.2/sts-2.1.2'
w='/mnt/c/'+n.as_posix()[3:]
with (r/'results/nist_execution.log').open('w',encoding='utf-8') as f:
 p=subprocess.run(['wsl','-d','Ubuntu','--cd',w,'--','./assess','1000000'],input='0\ndata/itida.bin\n1\n0\n100\n1\n',text=True,stdout=f,stderr=subprocess.STDOUT)
print(p.returncode)
