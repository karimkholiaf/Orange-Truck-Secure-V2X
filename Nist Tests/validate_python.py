from pathlib import Path
import sys,json,time,hashlib,importlib.util,subprocess
R=Path(__file__).resolve().parent                        # Grad2/Nist Tests (nist, results, sources)
PY=R.parent/'AES_GCM'                            # current Python AES-GCM model (python_model), the one the car uses
VHDL=R.parent/'zArchive'/'FPGA old versions'/'AES GCM'/'tb'/'thesis_tests'   # VHDL tests and their logs
sys.path.insert(0,str(PY))
from python_model import encrypt,decrypt,encrypt_block
from python_model.key_expansion_rtl import key_expansion
from python_model.mixcolumns_rtl import mix_columns
from python_model.gf128_mul import gf128_mul
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
vectors=json.loads((R/'results/vectors.json').read_text());records=[];start=time.perf_counter()
for v in vectors:
 k,iv,a,p,c,t=(bytes.fromhex(v[n]) for n in ['key','iv','aad','plaintext','ciphertext','tag'])
 got,tag=encrypt(k,iv,p,a);assert (got,tag)==(c,t);assert got+tag==AESGCM(k).encrypt(iv,p,a)
 assert decrypt(k,iv,c,a,t)==p;assert decrypt(k,iv,c,a,bytes([t[0]^1])+t[1:]) is None
 records.append({**v,'python_ciphertext':got.hex(),'python_tag':tag.hex(),'match':True})
for k,p,c in [('2b7e151628aed2a6abf7158809cf4f3c','3243f6a8885a308d313198a2e0370734','3925841d02dc09fbdc118597196a0b32'),('000102030405060708090a0b0c0d0e0f','00112233445566778899aabbccddeeff','69c4e0d86a7b0430d8cdb78070b4c55a')]:assert encrypt_block(bytes.fromhex(p),bytes.fromhex(k)).hex()==c
assert gf128_mul(int('0388dace60b6a392f328c2b971b2fe78',16),int('66e94bd4ef8a2c3b884cfa59ca342b2e',16))==int('5e2ec746917062882c85b0685353deb7',16)
for n in [0,1,15,16,17,4096]:
 c,t=encrypt(bytes(16),n.to_bytes(12,'big'),bytes(n));assert decrypt(bytes(16),n.to_bytes(12,'big'),c,b'',t)==bytes(n)
try:encrypt(bytes(16),bytes(12),bytes(4097));raise AssertionError('length not rejected')
except ValueError:pass
(R/'results/python_validation.json').write_text(json.dumps({'datasets':26,'encryptions':26,'decryptions':26,'bad_tags':26,'aes_vectors':2,'elapsed_s':time.perf_counter()-start,'cases':records},indent=2),encoding='utf-8')
start=time.perf_counter();encrypt(bytes(16),bytes(12),bytes(4096));print('All Python tests passed; 4096-byte seconds',time.perf_counter()-start)
