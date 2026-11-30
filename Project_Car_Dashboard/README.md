# Orange Truck dashboard and car software

Start: double-click the desktop **Autonomous Project Car** shortcut (or `Open Dashboard.cmd`). The dashboard opens at http://127.0.0.1:8091, connects to the car automatically and keeps retrying until **Disconnect**.

## How it runs
- **Laptop:** `launch.py` starts `supervise_dashboard.py`, which keeps `server.py` (web server + station) running.
- **Car (Raspberry Pi):** on connect, `server.py` copies `agent.py`, `autonomy.py`, `traffic.py`, `sign_detector.py`, `phone_sign_reader.py`, `sign_models` and the `v2x` package to the Pi over SSH and starts `agent.py`.
- **Encryption:** car = Python AES-GCM on the Pi (`..\AES_GCM_Redesign\python_model`); station = DE10 FPGA through the HPS service (`fpga_link.py`, SSH tunnel). If the DE10 is down both sides use plaintext and switch back automatically.
- **Arduino:** `firmware\CarDashboardController` (motors, steering servo, lights, 5 ultrasonic sensors, watchdog).

## Files
| File / folder | Purpose |
|---|---|
| `server.py`, `launch.py`, `supervise_dashboard.py` | Laptop web server, starter and watchdog |
| `web\` | Dashboard page (`index.html`, `app.js`, `style.css`) |
| `agent.py` | Car and station process: camera, Arduino, radio, status messages |
| `autonomy.py` | Lane following, recovery, parking manoeuvre |
| `traffic.py` | Sign, traffic-light and station-message driving rules |
| `sign_detector.py`, `phone_sign_reader.py`, `sign_models\` | Phone-sign detection (YOLO11n `phone_signs` + reader; old YOLO models kept for `MODE='yolo'`) |
| `phone_signs.py`, `phone_signs\` | The 19 phone sign images and their generator |
| `sign_training\` | Training set builder, `train.py` (run with `..\train_env`), `evaluate.py`, `dataset\` |
| `fpga_link.py`, `restore_de10.py/.cmd` | DE10 connection and recovery over COM5 |
| `pairing.py`, `pairing_service.py`, `PAIRING.md` | Laptop/Pi SSH pairing |
| `configure_radio.py`, `config.json` | Settings (`config.example.json` = template) |
| `lane_sim.py` | Driving simulator used by the tests |
| `test_*.py`, `run_tests.cmd` | Tests |
| `results\` | Recorded camera frames used by tests and sign training, event log, server log |
| `images\` | Screenshots used by `test_dashboard.py` |
| `private\` | Keys and message counters (never share or reset) |

## Tests
```powershell
python -m unittest test_autonomy test_traffic test_dashboard test_plaintext test_ultrasonics
```

Change history: `..\HANDOFF.md`.
