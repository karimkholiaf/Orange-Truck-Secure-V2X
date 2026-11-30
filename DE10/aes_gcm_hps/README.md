# DE10 AES-GCM HPS integration

This project reuses the verified DE10/bridge_test HPS platform and pinout and connects the existing AES_GCM_Redesign Quartus block design to a new VHDL register interface. Original bridge-test sources and boot files are preserved.

## Scope

AES-128-GCM, 96-bit IV, 32-byte AAD, 32-byte payload, 128-bit tag. This fixed hardware adapter matches the existing 80-byte V2X packet profile. The underlying AES-GCM core supports other lengths, but this adapter does not expose them.

## Registers

Physical base 0xFF210000, inherited from the verified bridge platform.

| Offset | Read | Write |
|---|---|---|
| 0 | ID 0xAE5C0001 | bit0 start, bit1 decrypt, bit2 reset/clear |
| 4 | Word index | Word index |
| 8 | Indexed data | Indexed input data, ignored while busy |
| 12 | bit0 busy, bit1 done, bit2 auth_ok, bit3 core_ready | ignored |

Indexed inputs: key words 0-3, IV 4-6, AAD 7-14, payload 15-22, expected tag 23-26. Each word is a big-endian slice of the corresponding byte string, transferred as a little-endian 32-bit MMIO register. Outputs: data 32-39, tag 40-43. Data reads return zero until done AND authenticated. A failed tag releases no plaintext. Completion clears input staging; adapter resets after reading outputs. No claim of certified side-channel resistance or complete physical zeroization.

## Files

- rtl/aes_hps_regs.vhd: register bank and transaction sequencer; std_logic/std_logic_vector state and counters.
- aes_hps_top.v: existing board/HPS pin wiring with AES register slave substituted.
- aes_hps.qsf/.qpf/.sdc: separate board project using existing generated HPS system and actual AES/GCM BDFs.
- software/fpga_adapter.py: Python3 HPS /dev/mem adapter. JSON stdin/stdout matches the project's CommandBackend contract. No software crypto fallback.
- software/check_aes.py and hardware_cases.json: 12 nonzero integration cases independently expected using cryptography AESGCM, including four bad-tag cases. These are custom integration vectors, not published NIST vectors; the original core's published-vector evidence remains separately recorded in AES_GCM_Redesign.
- sim/mmio_tb.vhd and simulate.do: actual BDF-export core plus wrapper, encryption/decryption/rejection/reuse assertions.
- tools/: verified transfer and one-time boot helpers.
- results/: actual logs and hashes; only hardware-check PASS logs prove board execution.
- images/: cropped source/log evidence, labelled as such; not fabricated GUI screenshots.

## Deployment constraints

Do not run the adapter against the original demo FPGA image. An access to an unmapped FPGA address can stall the HPS. First load this image with its compatible bridge_test.dtb, then verify its ID. Preserve original soc_system.rbf, soc_system.dtb, zImage and u-boot.scr; do not save the temporary U-Boot environment. UART COM5 at 115200 is used for the current bring-up.

Current simulation: PASS. Physical compilation/programming/testing results are recorded separately as they complete. Full Pi/network/ESP integration and second station hardware are separate acceptance steps.

## Build result
Quartus compilation passed with zero errors and 821 warnings, largely inherited HPS constraints/pin declarations plus unused status LEDs. Utilization: 2938 ALMs (7%), 4378 registers, five RAM blocks. Reported timing slacks are positive (minimum 0.077 ns); unconstrained HPS peripheral-clock warnings remain, so this is not a claim of complete timing sign-off for all peripherals. CLOCK_50 is AF14 and HPS DDR RZQ is D27, matching the working bridge build. Compressed RBF is 2,080,000 bytes.

## Physical result - 2026-11-08

PASS: loaded the compressed AES image through U-Boot; read peripheral ID AE5C0001; booted Ubuntu using bridge_test.dtb. All 12 nonzero encryption/decryption/bad-tag cases passed through direct HPS MMIO and again through the hardware-only JSON/RPC service. All match the project Python model and independent cryptography calculations. The measured approximately 1.0-1.4 ms values include HPS Python/MMIO overhead; they are not bare FPGA latency measurements.

Service is running for this boot on HPS 127.0.0.1:8765 from /home/root/project_crypto, using /home/root/fpga_adapter.py. V2X hps_service was made compatible with Python 3.5.2; executable adapter uses LF line endings. Sixteen V2X regression tests pass. This does not connect the Pi automatically: networking/SSH tunnel and selecting the hardware backend in the dashboard remain pending. Do not run another copy on the same port.

The board currently runs the AES image. Original boot-file hashes are unchanged (results/boot_preservation.json). No saveenv or permanent boot-script replacement was made; a normal reboot returns to the original demo. New aes_hps.rbf is saved as an extra boot-partition file. Run tools/boot_aes.py from the existing Ubuntu console for another one-time AES boot, then restart the HPS service. Never start memory-mapped tests against the original image.

Evidence gallery: images/index.html. Images are readable, cropped renderings of actual source and tool transcripts, explicitly labelled; they are not fabricated vendor-GUI screenshots. Raw logs and source hashes are retained beside them. Physical integration uses custom nonzero packet vectors; do not label these published NIST vectors or formal validation.
