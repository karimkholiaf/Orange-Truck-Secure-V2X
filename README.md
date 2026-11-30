# Grad 2 — folder map

Graduation project: secure V2X communication with AES-GCM (Python on the car, DE10 FPGA at the station) on the Orange Truck autonomous car.

## Live system — do not rename or move these four folders
The code finds them by name next to each other.

| Folder | What it is |
|---|---|
| `Project_Car_Dashboard` | Orange Truck dashboard (laptop server + web UI), car agent for the Pi, lane following, traffic signs, parking, sign model training |
| `V2X_Communication` | Message format, Python endpoint, ESP32 firmware, station application |
| `AES_GCM` | Final AES-GCM VHDL blocks (`rtl`), block diagrams (`quartus`) and the Python model used by the car (`python_model`); tests and evidence are in `zArchive` |
| `DE10` | DE10-Standard board: `aes_gcm_hps` = the project loaded on the FPGA (uses the blocks from `AES_GCM`; `softwarepga_adapter.py` runs on the board), `bridge_test` = its HPS system (soc_system). Linux image, SD-card backup and reference CD are in `zArchive\DE10 setup, recovery and evidence` |

Start the dashboard with `Open Project Car Dashboard.cmd` (or the desktop shortcut).

## Everything else

| Folder | What it is |
|---|---|
| `Thesis` | **Latest thesis only**: `Graduation Project Thesis Revised.docx/.pdf` |
| `Project progress updates` | Progress report PDFs (`HW project updates.pdf` and the update documents); build files are in `zArchive\Progress report build files` |
| `Nist Tests` | NIST randomness test run (`nist`), its results and the Python/VHDL comparison (`results`), the official NIST test-suite source (`sources`); tests the car's Python model in `AES_GCM\python_model` |
| `Presentations\pp` | Presentations, the literature deck (`litrature\output`) and the DE10 Part 4 deck |
| `zArchive` | Old report versions, old thesis version, last 2 thesis backups, car/system figures, original car presentation media, AES GCM zips, early ESP-NOW chat tests, the C5G second-FPGA project, older FPGA versions (`FPGA old versions`: AES128, first AES-GCM with `tb	hesis_tests` used for the thesis comparison, first DE10 LED test), the original car code (`Original car code`, the team's starting point), old notes |
| `train_env` | Python environment used only to train the sign model (can be deleted and reinstalled) |

## Notes
- `HANDOFF.md`: running log of every change to the system. `PROJECT_CONTEXT.md`: project overview.
- To undo the 25 Nov 2026 reorganisation: run `zArchive\UNDO_moves_20261125.ps1` (moves). Items sent to the Recycle Bin are listed in `zArchive\recycled_20261125.txt`.
- Old one-off builder scripts inside the moved folders (report and slide builders) may need a path fix if run again; the live system does not use them.
