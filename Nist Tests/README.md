# NIST tests and Python/VHDL comparison

| Item | What it is |
|---|---|
| `nist` | NIST STS 2.1.2 build and the full test run (`experiments/.../finalAnalysisReport.txt`) |
| `results` | Test inputs and outputs: `nist_summary.json`, `nist_finalAnalysisReport.txt`, `python_validation.json`, `python_vhdl_comparison.json/.csv`, `vectors.json`, logs |
| `sources` | Official NIST STS 2.1.2 download (`sts-2_1_2.zip`) |

Scripts (run from this folder). They test the current Python AES-GCM model, `..\AES_GCM\python_model`, the one the car uses. The 12.5 MB ciphertext corpus it generates is identical (same SHA-256) to the one the NIST suite tested. The VHDL comparison logs are in `..\zArchive\FPGA old versions\AES GCM\tb\thesis_tests`.

| Order | Script | What it does |
|---|---|---|
| 1 | `validate_python.py` | Checks the Python AES-GCM against the test vectors and the `cryptography` library |
| 2 | `generate_nist_corpus.py` | Creates the 100 x 1,000,000-bit ciphertext corpus |
| 3 | `compile_sts.py` | Builds the NIST suite in WSL |
| 4 | `run_sts.py` | Runs the NIST tests (`./assess 1000000`) |
| 5 | `summarize_sts.py` | Writes `results/nist_summary.json` |
| 6 | `compare_capture.py` | Compares the captured VHDL outputs with Python |

Running them overwrites the files in `results`.
