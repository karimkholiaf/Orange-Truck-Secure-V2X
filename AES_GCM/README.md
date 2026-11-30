# AES-GCM design (final version)

| Folder | Used by |
|---|---|
| `rtl\aes`, `rtl\gcm` | VHDL blocks of AES-128 and GCM, compiled into the DE10 FPGA project (`..\DE10\aes_gcm_hps`) |
| `quartus` | Block diagrams `aes128.bdf` and `aes_gcm_core.bdf` with their block symbols (`.bsf`), also used by the DE10 project; `Open Quartus Project.cmd` opens this standalone project |
| `python_model` | Python AES-GCM with one module per VHDL block; used by the car (Raspberry Pi), the DE10 HPS service and the NIST tests |

Simulation scripts, testbenches, results and screenshots are in `..\zArchive\AES_GCM tests and evidence`.
