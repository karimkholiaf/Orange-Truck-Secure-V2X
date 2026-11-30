import json,re
from pathlib import Path
R=Path(__file__).resolve().parent                        # Grad2/Nist Tests (nist, results, sources)
VHDL=R.parent/'zArchive'/'FPGA old versions'/'AES GCM'/'tb'/'thesis_tests'   # VHDL tests and their logs
r=R;s=(VHDL/'results/captured_regression.log').read_text();data={};tags={};names={}
for i,h,n in re.findall(r'CAPTURE DATA (\d+) ([0-9a-f]+) (\d+)',s):data.setdefault(int(i),[]).append(h[:int(n)*2])
for i,h,b in re.findall(r"CAPTURE TAG (\d+) ([0-9a-f]+) '([01])'",s):tags[int(i)]=(h,b)
for i,name,mode in re.findall(r'PASS (\d+): (\S+) (encrypt|decrypt|bad_tag)',s):names[int(i)]=(name,mode)
v=json.loads((r/'results/python_validation.json').read_text());by={x['name']:x for x in v['cases']};out=[]
for i,(name,mode) in names.items():
 x=by[name];actual=''.join(data.get(i,[]));tag,auth=tags[i];expected=x['ciphertext'] if mode=='encrypt' else x['plaintext'] if mode=='decrypt' else ''
 assert actual==expected,(i,actual,expected);assert tag==x['tag'];assert auth==('0' if mode=='bad_tag' else '1')
 out.append({'transaction':i,'name':name,'mode':mode,'vhdl_output':actual,'vhdl_tag':tag,'auth_ok':int(auth),'python_match':True})
assert len(out)==78
(r/'results/python_vhdl_comparison.json').write_text(json.dumps(out,indent=2));print('Captured and compared',len(out),'VHDL transactions')
