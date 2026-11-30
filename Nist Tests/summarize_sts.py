import re,json,shutil
from pathlib import Path
R=Path(__file__).resolve().parent                        # Grad2/Nist Tests (nist, results, sources)
VHDL=R.parent/'zArchive'/'FPGA old versions'/'AES GCM'/'tb'/'thesis_tests'   # VHDL tests and their logs
r=R;f=r/'nist/sts-2.1.2/sts-2.1.2/experiments/AlgorithmTesting/finalAnalysisReport.txt';shutil.copyfile(f,r/'results/nist_finalAnalysisReport.txt')
g={}; rows=[]
for line in f.read_text().splitlines():
 m=re.match(r'\s*(?:\d+\s+){10}([\d.]+)(\s*\*)?\s+(\d+)/(\d+)(\s*\*)?\s+(\w+)',line)
 if not m:continue
 pv,flag,a,b,flag2,name=m.groups();row={'test':name,'uniformity_p':float(pv),'passing':int(a),'sequences':int(b),'failed':bool(flag or flag2)};rows.append(row);g.setdefault(name,[]).append(row)
s=[]
for n,v in g.items():
 x={'test':n,'components':len(v),'minimum_uniformity_p':min(z['uniformity_p'] for z in v),'passing_min':min(z['passing'] for z in v),'passing_max':max(z['passing'] for z in v),'sequences':v[0]['sequences'],'failed_components':sum(z['failed'] for z in v)};s.append(x)
(r/'results/nist_summary.json').write_text(json.dumps({'groups':s,'components':rows},indent=2));print(json.dumps(s,indent=2))
if (VHDL/'results/units.log').exists():shutil.copyfile(VHDL/'results/units.log',r/'results/itida_units.log')   # VHDL unit-test log (vsim -l results/units.log)
