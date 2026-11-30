from pathlib import Path
import sys,json,hashlib,time,concurrent.futures
R=Path(__file__).resolve().parent                        # Grad2/Nist Tests (nist, results, sources)
PY=R.parent/'AES_GCM'                            # current Python AES-GCM model (python_model), the one the car uses
VHDL=R.parent/'zArchive'/'FPGA old versions'/'AES GCM'/'tb'/'thesis_tests'   # VHDL tests and their logs
sys.path.insert(0,str(PY))
from python_model import encrypt
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
KEY=bytes.fromhex('00112233445566778899aabbccddeeff');N=100;BYTES=125000

def generate(index):
 out=bytearray();packet=0
 while len(out)<BYTES:
  n=min(4096,BYTES-len(out));iv=(index*1000+packet+1).to_bytes(12,'big');plain=bytes(n)
  c,t=encrypt(KEY,iv,plain,b'ITIDA-NIST');assert c+t==AESGCM(KEY).encrypt(iv,plain,b'ITIDA-NIST')
  out.extend(c);packet+=1
 return index,bytes(out),packet

if __name__=='__main__':
 start=time.perf_counter();rows=[];data=[None]*N
 with concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool:
  for i,b,packets in pool.map(generate,range(N)):
   data[i]=b;rows.append({'sequence':i,'sha256':hashlib.sha256(b).hexdigest(),'packets':packets})
   if (i+1)%10==0:print('Sequences generated',i+1,flush=True)
 corpus=b''.join(data);(R/'results/nist_ciphertext.bin').write_bytes(corpus)
 (R/'results/nist_corpus_manifest.json').write_text(json.dumps({'sequences':N,'bits_per_sequence':BYTES*8,'key':KEY.hex(),'plaintext':'zero bytes','aad':'ITIDA-NIST','iv_rule':'96-bit big-endian sequence_index*1000+packet_index+1','max_packet_bytes':4096,'sha256':hashlib.sha256(corpus).hexdigest(),'openssl_all_packets_match':True,'elapsed_seconds':time.perf_counter()-start,'rows':rows},indent=2),encoding='utf-8')
 print('Saved corpus',len(corpus),'bytes',flush=True)
