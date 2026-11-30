# Graduation project context

## Current project status - 8 November 2026 (Africa/Cairo)

This summary supersedes conflicting historical notes below. Hardware connection details describe the last verified session, not a fresh availability check.

### Completed and verified
- App name: **Orange Truck**. White/orange theme, generated circular orange Cybertruck-style logo, centered camera, WASD controls below, Manual/Automatic selector at top right, corrected navigation highlighting. Battery display omitted at the user's request. Visible Demo wording replaced by Offline preview.
- App Connect/Reconnect manages SSH tunnels from Pi through laptop to DE10 HPS and checks actual FPGA processing. Car encryption/decryption uses FPGA with no software fallback. Station on COM8 still uses explicitly labelled software AES-GCM.
- Laptop-to-FPGA and Pi-to-FPGA: 12 custom nonzero encryption/decryption/bad-tag cases passed on each path. Two-way real ESP-NOW messages and authenticated receipts verified. These integration vectors are separate from published AES/GCM core-vector tests.
- Camera approximately 10 FPS in the latest live check. Latest lane detector uses horizontal-band tracking, local contrast, overlapping polynomial windows and bounded short-gap continuation. It still requires both supported lane boundaries.
- Latest reported failure reproduced across 230 recorded frames: old detector accepted 0/230, revised detector accepted 230/230. Recording largely shows one track position, not a full driving lap. Controller replay with simulated motors had no unnecessary stops. All 28 Python tests passed. Thirty subsequent live one-second samples were lane-ready; real motor output remained 0.
- Automatic recovery: immediately stop on invalid lane; resume only after three valid frames within two seconds while camera and heartbeat remain fresh. Timeout, stale camera, lost heartbeat or explicit Stop cancels Automatic and requires a new start.

### Still pending
1. **Continuous physical autonomous-driving validation.** Detector replay and stationary live checks do not prove reliable moving-track behavior. No obstacle avoidance is implemented.
2. Persistent DE10 Ethernet address, AES image boot and HPS service startup after board reboot. Current board setup remains temporary; original boot files preserved.
3. Second FPGA/HPS endpoint for the station; station crypto is currently software.
4. Complete Quartus generated-IP/timing warning review and improve the low-confidence power estimate. Do not describe timing as fully signed off or the estimate as measured board power.

### Current evidence and entry points
- Dashboard: Project_Car_Dashboard/launch.py, web/, agent.py, autonomy.py, fpga_link.py.
- Latest lane evidence: Project_Car_Dashboard/results/lane_sequence_20261108/ (capture.json, baseline.json, replay_new.json, controller_dry_run.json, live_after.json).
- Latest live camera screenshot: Project_Car_Dashboard/images/lane_sequence_fix_live.png.
- Actual Quartus/ModelSim GUI gallery: DE10/aes_gcm_hps/images/gui/index.html. Older rendered source/log images are separate evidence, not vendor GUI captures.
- Last verified route: Pi uav.local -> hotspot -> laptop -> Ethernet -> DE10 169.254.152.241 -> HPS loopback service 8765 -> FPGA. App Pi-side tunnel port 18766. Laptop must remain connected to both networks.


Last updated: 2026-11-08 (Africa/Cairo).

## 1. Purpose and how to use this file

This is the handoff and context index for the entire Grad2 project, not only the car. It records user-confirmed requirements, inspected files, previous test evidence, and remaining work. Historical passing tests do not validate a future redesign. Update this file when a component, interface, test result, or decision changes.

The user prefers English replies even when speaking Arabic, concise practical steps, and clarification questions one at a time. Do not confuse intended features with tested behavior. Do not include passwords or private keys in this document.

The user requires clear screenshots during work: show each whole block with every input/output and readable labels, leaving margins. New synthesizable VHDL must use std_logic/std_logic_vector declarations, including counters and FSM state; do not declare natural variables. The earlier simulation-only restriction is historical: DE10-Standard hardware integration has since been verified; see current status above.

## 2. Goal and agreed system architecture

Build a functioning autonomous car and demonstrate bidirectional authenticated, encrypted V2X-style communication between the car and a station. The second endpoint is provisionally a station rather than a second car to simplify the demonstration.

### 2.1 Car-side data flow

Raspberry Pi application supplies key, plaintext, IV and other AES-GCM inputs -> DE10-Standard HPS software -> FPGA fabric implementing AES-GCM -> ciphertext and authentication tag return to HPS -> Raspberry Pi -> ESP32 -> ESP-NOW wireless link.

The reverse receive path must verify the tag and decrypt before the application uses the plaintext. Transport framing, IV/AAD/tag carriage, pair-key provisioning and replay handling are now defined and implemented for the v1 prototype in V2X_Communication/PROTOCOL.md; physical acceptance remains pending. The secret key is an input to the local cryptographic hardware, not an agreed field of the wireless message.

### 2.2 Station-side data flow

ESP32 <-> HPS <-> FPGA AES-GCM hardware. No Raspberry Pi is planned at the station. The v1 implementation connects ESP32 directly to HPS over USB serial; no Arduino intermediary is needed for this path. The station board may differ from DE10-Standard but must include an HPS or equivalent hard processor system. Both ends must support transmit and receive, encryption and authenticated decryption.

### 2.3 Decisions and open interfaces

| Item | Current decision |
|---|---|
| First FPGA board | DE10-Standard |
| Diagram/integration tool | Quartus |
| AES hardware | One reusable AES-128 core within AES-GCM |
| AES implementation direction | Clearly connected transformation modules, round control, state storage and feedback; initial AddRoundKey and final-round MixColumns bypass |
| Python | Corresponding module structure and terminology so software, RTL and diagrams can be explained together |
| Pi to HPS transport | v1: loopback TCP service through SSH port forwarding; actual HPS network/runtime setup pending |
| HPS to FPGA | Existing lightweight bridge bring-up is available as a starting point; AES register/stream interface is not implemented |
| Message contents and format | v1 implemented: 80-byte V2X-inspired awareness/hazard/receipt frame; see V2X_Communication/PROTOCOL.md |
| Key provisioning/sharing | Fresh random pair key provisioned locally and securely copied; no key on radio |
| Station hardware/intermediary | ESP32 USB directly to HPS-equipped FPGA board; no Pi or intermediary Arduino in v1 |
| IV generation, persistence, AAD, replay protection, fragmentation | Implemented/tested in software: sender ID + durable sequence IV, 32-byte AAD, authenticated replay/freshness checks; 80-byte packet needs no fragmentation |

## 3. Current status

| Component | Status and evidence |
|---|---|
| Car motor repair | User reports repaired on 2026-11-07 |
| Manual car control | User reports working after repair and Arduino USB reconnection |
| Autonomous lane following | PENDING: only manual driving tested; user expectation that autonomous probably works is not validation |
| Arduino firmware | Saved project firmware compiled, uploaded and verified; serial startup and zero-speed/lights-off responses checked from laptop and Pi |
| ESP-NOW | Standalone two-ESP32 chat works, each attached to a different laptop; user confirmed |
| AES-GCM RTL/Python | New `AES_GCM_Redesign/` implements the agreed modular structure; Python and actual Quartus schematic-export regressions passed on 2026-11-07. See section 3.2 |
| AES on physical FPGA | NOT DEPLOYED / NOT TESTED |
| DE10 general bring-up | Separate LED/switch and HPS-to-FPGA register tests recorded as successful in DE10/bridge_test/STATUS.md |
| End-to-end encrypted wireless chain | Not integrated or validated |
| Car web dashboard and sensor features | Present in code, not established as working in this chat |
| Current network reachability | Variable; final SSH check while writing this file could not resolve uav.local. This does not undo earlier successful access |

### 3.1 Historical crypto evidence, not redesign acceptance

Existing AES-GCM regression logs end with ALL TRANSACTION TESTS PASSED. The original/modular equivalence log reports interfaces matched on every checked clock. book/itida/results/python_vhdl_comparison.json contains 78 matching records. Python validation and NIST STS artifacts also exist. These are historical evidence for their generating versions only. After restructuring, rerun independent known-answer, round-trip, tampering, boundary, handshake and equivalence tests. NIST statistical results are not proof of cryptographic security or FPGA deployment.

### 3.2 Current AES-GCM redesign evidence (2026-11-07)

The active redesign is `AES_GCM_Redesign/`. Start with its README.md and docs/ARCHITECTURE.md. Original AES128, AES GCM and book code/results were preserved.

- Two editable, electrically connected Quartus BDF hierarchies: `quartus/aes_gcm_core.bdf` and `quartus/aes128.bdf`. Matching named nets connect distant ports. Quartus compiles the BDF sources, not the alternate generated VHDL tops.
- One reusable AES-128 core, reusable round datapath, explicit std_logic_vector control, separate GHASH feedback/multiplier, tag verification and an authenticated output buffer. Python mirrors these responsibilities functionally, not cycle by cycle.
- Current prototype profile: 128-bit key/tag, 96-bit IV, up to 4096 bytes each of AAD and payload. V2X v1 uses 32-byte AAD and 32-byte plaintext, within these limits; see V2X_Communication/PROTOCOL.md.
- Fresh Python reference validation: 38 datasets and 221 checks passed against cryptography/OpenSSL.
- The actual Quartus schematics were exported to VHDL and simulated in ModelSim SE 6.3a: 183 transactions passed, with reset-abort, invalid-length/recovery, input pause/output backpressure and unauthenticated-output checks. AES/key-expansion/MixColumns unit tests also passed.
- Quartus Lite 25.1std full compile succeeded for 5CSXFC6D6F31C6: 2,369 ALMs, 2,528 registers, four RAM blocks, 32,768 memory bits, no DSPs. Core target 50 MHz; minimum reported setup slack 7.664 ns and hold slack 0.122 ns. Two warnings: RAM pass-through inference and unavailable licensed LogicLock feature.
- This is a core-only virtual-I/O fit, not an HPS-integrated design. No AES deployment or physical throughput measurement. The user explicitly says the board is not connected and to finish redesign/simulation first.
- `Verify.cmd` / `Verify.ps1` reruns Python, exports the current BDFs and tests those connections. `-Compile` adds fit/timing. `Open Quartus Project.cmd` and `Open Simulation.cmd` are launchers. Generator reruns overwrite BDF edits; read the README first.
- `results/` contains actual logs; `screenshots/` contains native app captures, full-port block detail views, and capture metadata. Old crypto evidence remains historical for the old versions; the evidence above applies only to this redesign snapshot.

Still pending: HPS adapter/register protocol, Pi↔HPS transport, key/IV lifecycle, replay/packet design, hardware testing and end-to-end ESP-NOW integration. Autonomous car testing remains pending. Do not replace thesis/slide results automatically.

## 4. Folder map

| Path relative to Grad2 | Purpose |
|---|---|
| AES128/ | Original AES-128 VHDL, testbenches, HDL Designer material, simulations and module documentation |
| AES_GCM_Redesign/ | Current modular Quartus BDF/RTL/Python redesign, tests, screenshots and new validation evidence |
| AES GCM/ | AES-GCM extension, Python demo, VHDL, reference-vector generator, tests, reports and simulator artifacts |
| AES GCM/modular_5_person/ | Existing five-person GCM split, standalone explanations and equivalence tests; candidate reference, not automatically the final design |
| book/ | Report history and rewrite work; older versions are retained |
| book/itida/ | Main thesis, modular Python, copied VHDL, validation and NIST work, figures and editorial helpers |
| V2X_Communication/ | Current V2X v1 packet spec, Pi/HPS Python communication, ESP bridge firmware, tests and images |
| car control/ | Local GitHub checkout of the car project plus Arduino sketch; separate from live Pi checkout |
| Project Codes/comm esp/ | Current one-board-per-window ESP-NOW chat and portable second-laptop package |
| Project Codes/comm esp 1 laptop - Copy/ | Older two-board/two-panel single-laptop chat variant |
| Project Codes/de10 setup/ | DE10 explanation documents and presentations, not the actual Quartus implementation |
| DE10/ | Actual DE10 projects, HPS/Linux bring-up, bridge tests, backups, logs and reference sources moved from K:/DE10 |
| pp/ | Presentations, templates and literature material |
| arduino code.txt | Original saved motor-controller source used for firmware upload |
| other guys codes.txt | Original external project links and access notes; contains credentials, do not reproduce its contents in shared documentation |

## 5. Car Control

### 5.1 Locations and access

- Upstream: https://github.com/mostafa-mesbah/Autonomous-car-using-pi5
- Local checkout: Grad2/car control.
- Pi checkout: /home/uav/grad/Autonomous-car-using-pi5.
- Pi: Raspberry Pi 5 Model B Rev 1.0, Ubuntu 24.04.4 LTS when inspected.
- SSH user: uav; hostname: uav.local; saved laptop SSH alias: autonomous-project-car (renamed for Autonomous Project Car).
- Previously observed IP: 172.22.77.21; DHCP address is not guaranteed current.
- Desktop shortcut: Project Car Code.lnk. Opens VS Code Remote SSH on the Pi project.
- SSH configuration and dedicated key are in the laptop user's .ssh directory; do not publish key contents.
- Python environment: /home/uav/grad/venv; interpreter: /home/uav/grad/venv/bin/python.
- Run task on Pi: .vscode/tasks.json, label Run Car, Ctrl+Shift+B; working directory Base_arch, command python main.py using that environment.
- Current hotspot SSID is not confirmed. Both laptop and Pi must share a reachable network. Renaming a hotspot can prevent automatic Pi reconnection.

The local checkout and Pi checkout are not automatically synchronized. Earlier Pi inspection found modifications in main.py, ai_model/detector.py, car_movement/autonomous_car.py and telemetry JSON, plus temporary files. Preserve these changes; do not overwrite the Pi with the local checkout blindly. The upstream revision observed was 15a3ab6. Recheck before treating either copy as current.

### 5.2 Run, edit and stop

1. Connect laptop and Pi to the same network; connect Arduino USB to the Pi.
2. Open Project Car Code. If VS Code asks the remote OS, choose Linux.
3. Open Base_arch/main.py. Ctrl+S saves edits on the Pi.
4. Ctrl+Shift+B launches Run Car. Wait for the mode menu; startup loads dependencies/models.
5. Enter m for manual mode. At Enter command, enter one command and press Enter.
6. To finish manual mode, send s, then stop. At the returned menu press Ctrl+C.
7. Restart after edits with Ctrl+Shift+B; do not launch a second instance while one is starting/running.

| Manual command | Meaning |
|---|---|
| f 50 | Forward request with PWM value 50 |
| b 50 | Backward request with PWM value 50 |
| s | Stop motors |
| t 90 | Steering angle request; actual straight position requires calibration |
| stop | Stop and leave manual mode |
| lon / loff | Lights on / off |
| flashon / flashoff | Flashing on / off |

PWM values are 0-255, not measured vehicle speed. Python accepts steering 50-140 degrees; current Arduino sketch clamps to 60-130 with center 94. Verify calibration before changing this. Movement persists until stopped; exiting a terminal is not a reliable motor stop.

Autonomous (PENDING TEST): select a, then s at the start prompt. This can initiate movement immediately. While autonomous mode is running, s requests stop. Test only after motor direction, steering and stop behavior are checked, on a suitable clear track. Do not mark autonomous functionality passed based on menu availability.

### 5.3 Arduino and wiring assumptions

Firmware source: car control/arduino/CarController/CarController.ino, copied from arduino code.txt. Target arduino:avr:uno; Servo library 1.3.0 was installed. Upload on laptop COM9 succeeded with verification. Serial rate 115200. Firmware backup was saved at C:/Users/Keam5/AppData/Local/Temp/car-firmware-before-20261105-115259.hex (temporary location; retention not guaranteed).

| Function | Arduino pin |
|---|---|
| Motor channel 1 direction / PWM | D4 / D5 |
| Motor channel 2 direction / PWM | D7 / D6 |
| Steering servo | D3 |
| Front / back light relays | D2 / D13 |

The driver is a Cytron MDD20A. Motor wiring and physical mounting determine forward direction. The sketch currently sends direction LOW for forward and HIGH for backward; do not infer physical forward solely from M1A/M1B button names. Verify both wheels with the chassis supported. User reports manual movement working, but detailed direction/calibration acceptance was not independently recorded.

Pi ports previously confirmed: Arduino /dev/ttyACM0; ESP32 CP2102 /dev/ttyUSB0. The Arduino USB identity is usb-Arduino__www.arduino.cc__0043_054403A4237351601A18-if00. Prefer a verified stable identity when improving port selection; never substitute the ESP32 port for a missing Arduino.

### 5.4 Troubleshooting history

- Missing /dev/ttyACM0 was caused by Arduino USB disconnection; user reconnected it successfully.
- Earlier firmware did not produce expected responses; saved firmware was uploaded and subsequently responded correctly on both laptop and Pi.
- One motor failed M1A/M1B driver-button tests while the other worked. A 2.2 V bench test drew no displayed current; that alone did not prove motor failure. User now reports repair and working manual control. Repair details are unknown.
- Driver test buttons run motors at full speed; use brief taps with wheels raised. Power off before changing wiring.
- Existing controller code writes commands without receiving acknowledgments; a terminal echo is not proof of physical execution.
- Camera, AI, parking, crash sensing, lights and cloud telemetry require their own verification. Earlier live main.py had sync_client.start() commented out.

## 6. AES-128, AES-GCM and corresponding Python

### 6.1 Design requirements

The original code was considered too complex/disconnected from the explanatory diagrams. The new AES_GCM_Redesign implements meaningful connected modules, reuses/adapts existing arithmetic, and aligns Python structure. See section 3.2 and its architecture guide for the current implementation; the following tables describe the older baseline.

AES-128 should expose SubBytes, ShiftRows, MixColumns, AddRoundKey, Key Expansion, state storage and round control. AES-GCM should expose counter setup/increment, the shared AES service, payload XOR, GHASH/multiplication and tag generation/verification, with necessary buffers and handshakes. Repeated AES boxes in an algorithm illustration need not be duplicate circuits. The user's two-block GCM illustration is explanatory, not a 256-bit message limit.

Reuse one complete AES-128 core across GCM operations. A reusable round datapath is the proposed AES implementation direction. Hardware schedules H=AES_K(0), the J0 tag mask, and encrypted payload counters. Define the exact interfaces and scheduling before editing RTL/Python. Throughput targets are not yet set; measure performance rather than claiming sufficiency.

Existing profile: AES-128 key, 96-bit IV, 128-bit tag, byte-aligned AAD/payload, default 4096-byte limits for each. These describe current code, not a newly approved final message specification. Existing authenticated decryption buffers plaintext until tag acceptance; preserve this property. GCM decryption uses AES encryption of counters, not inverse AES rounds. Ensure unique IVs per key in the final system.

### 6.2 Core file responsibilities

| Filename | Role |
|---|---|
| aes128_struct.vhd | Structural AES-128 integration |
| aes_control_fsm.vhd | AES operation/round sequencing |
| sub_byte_behavioral.vhd | Byte substitution |
| shift_rows_behavioral.vhd | State byte permutation |
| mixcolumns_rtl.vhd | GF(2^8) column transformation |
| add_round_key_behavioral.vhd | XOR with round key |
| key_expansion_rtl.vhd | Round-key generation |
| reg_rtl.vhd | State register |
| aes_gcm.vhd | GCM top-level/controller in original tree; integration wrapper in modular split |
| gcm_pkg.vhd | Shared types/constants/helpers |
| gf128_mul.vhd | GHASH GF(2^128) multiplication |
| gcm_setup.vhd | Modular setup, J0/H/tag-mask preparation |
| gcm_ctr.vhd | Modular counter and payload processing |
| gcm_ghash.vhd | Modular authentication accumulation |
| gcm_auth_buffer.vhd | Modular tag check and output buffering |
| gcm_controller.vhd | Modular sequencing and handshakes |

The only Python AES-GCM model is AES_GCM_Redesign/python_model (used by the car, the station service and the NIST tests); see its README and current validation logs.

run_sim.do and run_units.do run simulations; modular run_equivalence.do compares old and split interfaces. scripts/generate_tests.py creates independent vectors. Historical ModelSim location in README commands is C:/FPGAdv81LSPS/Modeltech/win32/vsim.exe; verify installed location/license before reuse. Generated work libraries and waveform files are not source code.

## 7. DE10-Standard / HPS / Quartus

### 7.1 Verified tooling and location

Quartus Prime Lite 25.1std.0 build 1129 is installed at K:/altera_lite/25.1std. quartus_sh --version ran successfully. Device database query confirmed 5CSXFC6D6F31C6; Cyclone V device support, Platform Designer executables, and HPS IP directories are present. Questa Altera FPGA Starter is also registered as installed; simulation/license operation has not been checked in this task.

Use .bdf block diagrams for visible RTL module connections and Platform Designer for HPS-system integration. The redesigned core has now been compiled and fitted for the DE10-Standard device (section 3.2). HPS integration and physical AES deployment remain pending.

The whole former K:/DE10 tree is now Grad2/DE10 (1182 files at relocation). Three presentation helper scripts had old paths updated. Historical logs/screenshots may retain old paths. Compiled/generated caches may need regeneration after relocation, especially with spaces in the new path. Old-source cleanup was blocked: 23 duplicate reference files remained at K:/DE10 at last verification; user was told they could delete that old directory manually. Do not assume cleanup completed.

### 7.2 Existing physical bring-up evidence

DE10/bridge_test/STATUS.md records a separate successful HPS bridge test; it explicitly is not AES-GCM. Recorded tests include original LED/switch JTAG operation, Ubuntu 16.04.2/kernel 4.5.0 boot, ID/scratch/LED access through the lightweight bridge and user-confirmed alternating LEDs. Current live board state is not verified.

Register base 0xFF210000: ID offset 0, scratch offset 4, LEDs offset 8, reserved offset 12. Expected ID 0xDE100004. These registers belong to the bridge test only, not the future AES interface. Never run check_bridge.py against an unrelated bitstream; unmapped accesses can stall the board.

The recorded build succeeded with zero errors but warnings remain (compile log reports 814). Recorded minimum worst-case slack was 0.077 ns. Compressed RBF was required by the existing boot environment. The documented boot procedure uses a matching test DTB and one-time U-Boot commands, preserving the original boot files/defaults. Follow STATUS.md rather than guessing boot commands.

### 7.3 DE10 file guide

| Location | Purpose |
|---|---|
| de10_test/de10_test.v, .qpf, .qsf, .sdc | Original LED/switch RTL, project, assignments and timing constraints |
| bridge_test/bridge_test.v, .qpf, .qsf, .sdc | HPS register-demo top level and Quartus project |
| bridge_test/soc_system.qsys | Platform Designer source system |
| bridge_test/soc_system.sopcinfo | Generated system metadata |
| bridge_test/ip/bridge_test_regs/ | Custom Avalon register block and component files |
| bridge_test/tests/bridge_test_regs_tb.v | Register block simulation testbench |
| bridge_test/software/check_bridge.py | HPS register/LED test through mapped physical memory |
| bridge_test/software/receive_bitstream.py | Bitstream transfer helper |
| bridge_test/tools/ | UART capture, YMODEM transfer, device-tree preparation and test-boot helpers |
| bridge_test/deployment/ | RBF/DTB and boot instructions for the test design |
| bridge_test/hps_isw_handoff/ | Generated HPS software handoff |
| logs/ | Recorded UART boot and test evidence |
| backups/ | Original boot-file backups |
| linux/ | HPS Linux support material |
| reference/ | Imported reference designs; distinguish third-party source from project work |
| presentation/ | Generated explanations, screenshots and build/capture helpers |

## 8. ESP-NOW communication

Primary folder: Project Codes/comm esp. Open Chat.cmd starts the one-board-per-window app; portable/ contains the packaged second-laptop executable. ESP32_Wireless_Chat/ESP32_Wireless_Chat.ino is loaded on both boards; chat.py is the laptop UI, test_wireless.py is the test runner. ESP_NOW_PROJECT_GUIDE.txt is the detailed handoff.

Saved test evidence reports 5/5 messages each direction, on COM7 and COM8, using ESP32 core 3.3.12. These port names are historical, not fixed. User confirms actual two-laptop operation. This is unencrypted broadcast on channel 1, 200-byte messages, best-effort delivery without application acknowledgments/retries. TX queued is not delivery confirmation. Pi integration, authenticated packet format, key management and bidirectional crypto integration remain pending.

Project Codes/comm esp 1 laptop - Copy is the older two-panel variant, not a second independent protocol implementation. Build/packaging outputs and logs are artifacts, not firmware source.

## 9. Reports, slides and supporting material

- Main report: book/itida/Graduation Project Thesis.docx.
- Main presentation for now: pp/ITIDA_V2X_Autonomous_Vehicle_Security.pptx.
- User requests provisional placeholders for code, results and images of code/results when revising the report to the new design. This context task does not edit the thesis or slides.
- Existing results/code figures must not be presented as validation of a redesigned implementation.
- book/Final Report 2*.docx are retained history, not the selected main report.
- book/itida/README.md is stale in naming ITIDA Final Report.docx; the selected actual file is Graduation Project Thesis.docx.
- car control/web_app/README.md lists some files absent from the checkout; verify actual code rather than treating its feature list as implemented/tested.
- Report build/rewrite/render/audit helpers, figures and QA artifacts are supporting work. Their presence does not authorize rerunning external paraphrasing services or changing prose.

## 10. Next work and acceptance gates

1. Review the implemented AES/GCM module boundaries and complete-port Quartus captures in AES_GCM_Redesign.
2. Maintain the corresponding VHDL/Python mapping; the redesign and its core simulations are implemented.
3. Preserve the new passing evidence and rerun Verify after changes; previous results apply only to their source snapshot.
4. Define and integrate the HPS register/buffer interface using existing bridge experience. The standalone core fit is complete; integrated fit and physical testing are pending.
5. Choose Pi-HPS transport and implement simple host-side transfer software.
6. Research real V2V/V2X message fields and select demonstration payload, AAD, IV/tag envelope, length encoding and fragmentation.
7. Decide key provisioning, IV uniqueness/persistence and replay protection; choose station board and ESP/HPS interface.
8. Integrate car-to-station and station-to-car authenticated encryption. Reject invalid tags before use.
9. Test autonomous car behavior separately; manual success is not autonomous validation.
10. Update thesis and slides with approved diagrams/code/results; replace placeholders only after verification.

Open details can remain explicitly undecided rather than blocking independent VHDL/Python work. No final message format, throughput requirement, station board, hotspot name or motor voltage should be invented.

## 11. Source/configuration inventory

The inventory below groups authored code and key configuration by location. Empty __init__.py files are package markers. Repeated RTL/Python copies remain distinct paths. Generated caches, simulator libraries, bundled runtimes, third-party reference trees, NIST vendor source, build output and screenshot collections are summarized in the folder guide rather than expanded line by line. Names/symbol summaries describe file structure, not proof of runtime correctness.

### car control/Base_arch

- `__init__.py` — Package initialization/exports.
- `check_area.py` — Defines generate_frames, index, video_feed.
- `fils/car_telemetry.json` — Configuration, model metadata or stored runtime data.
- `fils/config.json` — Configuration, model metadata or stored runtime data.
- `lane_depug.py` — Defines encode_frame_to_base64, apply_lane_result, process_camera, process_video, index, get_frames, video_play, video_pause, video_seek, main.
- `main.py` — Defines main.
- `modules/__init__.py` — Package initialization/exports.
- `modules/ai_model/__init__.py` — Package initialization/exports.
- `modules/ai_model/detector.py` — Defines TrafficDetector.
- `modules/ai_model/model.py` — Defines ModelControl.
- `modules/camera/__init__.py` — Package initialization/exports.
- `modules/camera/capture.py` — Defines CameraCapture.
- `modules/camera/frame_manger.py` — Defines FrameManager.
- `modules/camera/streaming.py` — Defines VideoStreamer.
- `modules/car_movement/__init__.py` — Package initialization/exports.
- `modules/car_movement/autonomous_car.py` — Defines AutonomousCar.
- `modules/car_movement/steer_smoother.py` — Defines SteeringSmoother.
- `modules/controller/__init__.py` — Package initialization/exports.
- `modules/controller/controller.py` — Defines ArduinoCarController.
- `modules/controller/esp32.py` — Defines ESP32Sensor.
- `modules/lane_detector/__init__.py` — Package initialization/exports.
- `modules/lane_detector/lane.py` — Defines dynamic_binary, preprocess_image, extract_longest_white_line, extract_left_right_lines, dilate_binary, compute_line_angle, classify_turn_with_direction, process_lane.
- `modules/missions/__init__.py` — Package initialization/exports.
- `modules/missions/mission.py` — Defines Mission.
- `modules/telemetry/__init__.py` — Package initialization/exports.
- `modules/telemetry/telem.py` — Defines TelemetryData.
- `modules/utils/__init__.py` — Package initialization/exports.
- `modules/utils/command_queue.py` — Defines CommandQueue.
- `modules/utils/input_handler.py` — Defines InputHandler.
- `modules/utils/temp_monitor.py` — Defines Temp_monitor.
- `modules/web_app/__init__.py` — Package initialization/exports.
- `modules/web_app/sync_to_app.py` — Defines TelemetryUploaderHandler, TelemetrySyncClient.
- `monitor.py` — Defines clear_screen, format_value, monitor.
- `templates/index.html` — Web page/template.
- `thread.py` — Defines find_car_pid, monitor_threads.

### car control/testing_scripts

- `camera_test.py` — Defines gen_frames, index, video.
- `esp32.py` — Top-level script/constants; inspect before execution.
- `Server_talker.py` — Defines get_temperature, move_forward, move_backward, turn_left, turn_right, stop, status_check, execute_command, check_for_commands, post_temperature_to_server, test_server_connection, main.
- `stm32_listner.py` — Defines find_stm32_port, main.

### car control/web_app

- `backend/app.py` — Defines CarStateManager, handle_connect, handle_disconnect, handle_select_car, handle_set_destination, handle_emergency_stop, handle_change_mode, index, dashboard, api_info, get_all_cars, get_car, receive_telemetry, clear_alerts.
- `backend/camera.py` — Defines CameraStream, MockCameraStream.
- `backend/config.json` — Configuration, model metadata or stored runtime data.
- `frontend/alerts.html` — Web page/template.
- `frontend/camera.html` — Web page/template.
- `frontend/css/style.css` — Web styling.
- `frontend/dashboard.html` — Web page/template.
- `frontend/history.html` — Web page/template.
- `frontend/index.html` — Web page/template.
- `frontend/js/dashboard.js` — Browser/application JavaScript.
- `frontend/js/map.js` — Browser/application JavaScript.
- `frontend/js/notifications.js` — Browser/application JavaScript.
- `frontend/js/socket-client.js` — Browser/application JavaScript.
- `frontend/map.html` — Web page/template.
- `pi5_client/car_simulator.py` — Defines load_config, simulate_yolo, simulate_lane, simulate_sensors, update_telemetry, main.
- `pi5_client/car_telemetry.json` — Configuration, model metadata or stored runtime data.
- `pi5_client/config.json` — Configuration, model metadata or stored runtime data.
- `pi5_client/sync_to_server.py` — Defines load_config, TelemetryUploader, main.

### car control/arduino

- `CarController/CarController.ino` — Arduino firmware sketch.

### AES128/hdl

- `add_round_key_behavioral.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `aes128_struct.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `aes128_tb_behavioral.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `aes_control_fsm.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `key_expansion_rtl.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `key_expansion_tb_behavioral.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `mixcolumns_rtl.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `mixcolumns_tb_behavioral.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `reg_rtl.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `shift_rows_behavioral.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `sub_byte_behavioral.vhd` — VHDL module/testbench (role follows module name and core guide above).

### AES GCM/hdl

- `add_round_key_behavioral.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `aes128_struct.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `aes_control_fsm.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `aes_gcm.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `gcm_pkg.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `gf128_mul.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `key_expansion_rtl.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `mixcolumns_rtl.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `reg_rtl.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `shift_rows_behavioral.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `sub_byte_behavioral.vhd` — VHDL module/testbench (role follows module name and core guide above).

### AES GCM/tb

- `aes128_tb_behavioral.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `aes_gcm_tb.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `gcm_units_tb.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `key_expansion_tb_behavioral.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `mixcolumns_tb_behavioral.vhd` — VHDL module/testbench (role follows module name and core guide above).

### AES GCM/scripts

- `build_report.js` — Browser/application JavaScript.
- `build_screenshot_report.js` — Browser/application JavaScript.
- `capture_all_code.py` — Top-level script/constants; inspect before execution.
- `capture_module_simulations.py` — Top-level script/constants; inspect before execution.
- `capture_sim.py` — Defines enum.
- `capture_simulations.py` — Top-level script/constants; inspect before execution.
- `generate_tests.py` — Defines rand, add.
- `gui_bridge.tcl` — Tool/component configuration script.
- `gui_capture.py` — Defines windows, activate, command, capture.
- `plot_results.py` — Top-level script/constants; inspect before execution.
- `test_python_interactive.py` — Defines cli, ReferenceTests.

### AES GCM/modular_5_person/hdl

- `add_round_key_behavioral.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `aes128_struct.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `aes_control_fsm.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `aes_gcm.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `gcm_auth_buffer.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `gcm_controller.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `gcm_ctr.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `gcm_ghash.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `gcm_pkg.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `gcm_setup.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `gf128_mul.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `key_expansion_rtl.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `mixcolumns_rtl.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `reg_rtl.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `shift_rows_behavioral.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `sub_byte_behavioral.vhd` — VHDL module/testbench (role follows module name and core guide above).

### AES GCM/modular_5_person/tb

- `aes128_tb_behavioral.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `aes_gcm_equivalence_tb.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `aes_gcm_reference.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `aes_gcm_tb.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `gcm_units_tb.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `key_expansion_tb_behavioral.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `mixcolumns_tb_behavioral.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `part1_setup_tb.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `part2_ctr_tb.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `part3_ghash_tb.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `part4_multiplier_tb.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `part5_helpers_tb.vhd` — VHDL module/testbench (role follows module name and core guide above).

### book/itida/vhdl/hdl

- `add_round_key_behavioral.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `aes128_struct.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `aes_control_fsm.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `aes_gcm.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `gcm_pkg.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `gf128_mul.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `key_expansion_rtl.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `mixcolumns_rtl.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `reg_rtl.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `shift_rows_behavioral.vhd` — VHDL module/testbench (role follows module name and core guide above).
- `sub_byte_behavioral.vhd` — VHDL module/testbench (role follows module name and core guide above).

### Project Codes/comm esp/ESP32_Wireless_Chat

- `ESP32_Wireless_Chat.ino` — Arduino firmware sketch.

### DE10/bridge_test/tools

- `boot_capture.py` — Top-level script/constants; inspect before execution.
- `prepare_device_tree.py` — Defines disable.
- `run_test_boot.py` — Top-level script/constants; inspect before execution.
- `save_working_bitstream.py` — Top-level script/constants; inspect before execution.
- `send_ymodem.py` — Top-level script/constants; inspect before execution.
- `serial_console.py` — Top-level script/constants; inspect before execution.

### DE10/bridge_test/software

- `check_bridge.py` — Defines main.
- `receive_bitstream.py` — Top-level script/constants; inspect before execution.

### DE10/bridge_test/ip

- `bridge_test_regs/bridge_test_regs.v` — Verilog module.

### Artifact conventions

- `results/`, `*.log`, `transcript`: saved execution evidence; check date and producing code.
- `*.wlf`, `*.vcd`: simulation waveforms.
- `screenshots/`, `figures/`, report QA images/PDFs: visual evidence and document assets.
- `work/`, `db/`, `incremental_db/`, `__pycache__/`, packaging/build folders: generated or intermediate work, not the primary source.
- `*.qpf`: Quartus project; `*.qsf`: assignments; `*.sdc`: timing constraints; `*.qsys`: Platform Designer source.
- `*.sof`, `*.rbf`: generated FPGA programming/configuration artifacts, tied to a specific design.
- `*.docx`, `*.pptx`, `*.pdf`, ZIP archives: reports, presentations, previews and packaged snapshots; use the selected main documents above.

### Screenshot delivery update (2026-11-07)
Current unchanged Quartus block crops (01�20) and fitter crop (22) remain in AES_GCM_Redesign/screenshots/cropped. Old waveform/regression crops and full-desktop duplicates were deleted. Current code and published-vector simulation figures are indexed in AES_GCM_Redesign/screenshots/index.html.


Published-vector verification update (2026-11-07): AES_GCM_Redesign now has a dedicated reproducible suite verifying project Python == actual BDF-exported VHDL == published expected results. AES-128: FIPS-197 Appendix B and C.1. AES-GCM: official NIST GCM-AES128 Example #5, nonzero 60-byte plaintext/20-byte AAD. Encryption, decryption and altered-tag rejection passed; no hardware test. See results/published_vector_comparison.json and screenshots/published_vectors under AES_GCM_Redesign. All current block images now use the published-vector run. Obsolete output images and desktop duplicates were deleted. The current gallery is AES_GCM_Redesign/screenshots/index.html: 121 code/port/wave figure pairs, 142 internal-value checks, complete port coverage for 20 scopes.


## V2X v1 implementation update � 2026-11-07

Requested order completed at code/simulation level: define messages (5), Pi/HPS link (3), ESP-NOW bridge (4). Start at V2X_Communication/README.md and PROTOCOL.md. This is an ETSI CAM/DENM-inspired project protocol, not a standards-interoperable encoding.

- Exactly 80 bytes: 32-byte authenticated header + 32-byte ciphertext + 16-byte tag. Two AAD blocks and two payload blocks match current FPGA interface. IV derived from sender ID and durable sequence. Pair key stays off radio.
- Awareness, hazard and authenticated receipt messages in both directions. Fields include position, speed, heading, acceleration, obstacle range, hazard, role and validity flags. Missing sensors remain unavailable; synthetic test data is marked. No motor commands added and no automatic autonomous driving changes.
- Pi/HPS interface: bounded JSON RPC over loopback TCP through SSH tunnel. Local station HPS uses same interface and ESP USB directly. Python >=3.8 required; old HPS image runtime must be checked before deployment.
- Persistent SQLite state reserves nonce sequence before encryption and updates replay high-water mark after authentication/freshness checks. State loss/rollback requires a fresh pair key. Default live client refuses software model; development requires explicit --allow-model.
- HPS FPGA adapter still missing: old LED register map is not used or assumed to be AES. The model service and a future executable adapter boundary are explicit, with no silent software fallback.
- ESP bridge compiled successfully for esp32:esp32:esp32, core 3.3.12: 884920 flash bytes, 45936 static RAM bytes. Original working chat remains untouched. Firmware was NOT uploaded; no new physical radio test.
- 16 Python test cases passed, including 80 single-byte packet alterations, durable replay/nonce tests, concurrency, socket framing and model rejection. Bidirectional local demo passed. Six ModelSim transactions using the actual BDF VHDL passed for the exact new application packets, independently cross-checked with AESGCM.
- 44 current code/design/result images in V2X_Communication/images/index.html, with source hashes. Main AES published-vector images remain valid; algorithm/RTL unchanged.
- New messages are not proof of physical end-to-end deployment. Physical FPGA bridge, HPS environment, radio upload/test, real telemetry and autonomous driving acceptance are pending.


## Current dashboard handoff - 2026-11-07

See HANDOFF.md in Grad2 for the authoritative current state, startup, file map, evidence and remaining work. Earlier development observations above are historical where superseded.

Current desktop shortcut opens localhost:8091. Pi Arduino, camera and car ESP plus local COM8 station are integrated. Both ESP firmware uploads and Arduino watchdog upload verified. Real bidirectional ESP-NOW with explicitly labelled software AES-GCM and authenticated receipts passed. Local DE10 HPS/FPGA AES-GCM tests now pass (2026-11-08); Pi networking and full-system hardware integration remain pending. See HANDOFF.md.

User confirmed motors moved/stopped in earlier raised-wheel tests and steering physically worked after car power was on. A later stale browser command-number issue was fixed; Arduino acknowledged forward/reverse afterward, but that later physical retest was not confirmed. Light control was removed at user request; lamps staying on remains unresolved hardware behavior.

Automatic is now an implemented lane-only OpenCV controller sharing dashboard devices. Explicit Start requires stable two-boundary lane detection, 1-80 PWM; lane/camera/heartbeat loss and Stop cancel it without auto-resume. Fifteen backend tests, browser checks and deployed Pi no-motion checks passed. Physical autonomous track validation is PENDING. It does not include the original traffic/obstacle/parking stack.

Next: physical lane-following acceptance and calibration; real sensors/required autonomy behavior; DE10 HPS/FPGA adapter and on-board vectors; final HPS station; full physical encrypted link acceptance and measured thesis evidence. See HANDOFF.md for details.


## DE10 hardware milestone - 2026-11-08

DE10/aes_gcm_hps compiled and loaded on the physical DE10. Twelve nonzero MMIO tests and twelve hardware RPC tests passed, including bad-tag rejection. Original boot files unchanged; temporary boot only. Correct SD: 64GB Ubuntu. Service is HPS loopback 8765; Pi connection and dashboard hardware backend remain pending. Full current details and evidence paths are in HANDOFF.md.


## Ethernet verified - 8 November 2026

- Laptop Ethernet: 1 Gbps, automatic address 169.254.152.240/16. DE10 eth0: carrier detected; temporary address 169.254.152.241/16 assigned via USB serial. Board address is NOT persistent and depends on the current laptop subnet. Wi-Fi unchanged.
- Laptop SSH alias project-car-fpga uses a dedicated public key and board host key verified through USB serial. No private keys in this repository.
- DE10/aes_gcm_hps/tools/verify_ethernet.py opens an ephemeral loopback SSH tunnel and verifies 12 custom nonzero encryption/decryption/bad-tag cases on the physical FPGA. All 12 passed, exact output and backend=fpga checked. Tunnel closed after testing.
- Results: DE10/aes_gcm_hps/results/ethernet_rpc.json. Actual GUI terminal screenshot: DE10/aes_gcm_hps/images/gui/ethernet_rpc_terminal.png, linked in the GUI gallery.
- HPS service stays loopback-only on 127.0.0.1:8765. Deployed FPGA unchanged.
- Pi uav.local still does not resolve. Pi-to-HPS tunnel and dashboard hardware crypto remain pending. These integration cases are distinct from the published standard-vector suite.


### Pi-to-FPGA verified - 8 November 2026
- Pi now reachable: uav.local / 172.22.77.21. Supersedes earlier offline status.
- Running temporary SSH tunnels: laptop localhost:18765 -> project-car-fpga localhost:8765; Pi reverse localhost:18765 -> laptop localhost:18765. Hidden ssh process IDs recorded in DE10/aes_gcm_hps/results/bench_tunnels.json. Laptop must stay on and connected to both networks.
- All 12 custom nonzero cases passed when executed ON Pi via /tmp/project_car_check_fpga.py, calling actual FPGA through the tunnels. Log: DE10/aes_gcm_hps/results/pi_fpga_rpc.txt; cropped live terminal screenshot in images/gui/pi_fpga_rpc_terminal.png.
- Dashboard config was NOT changed: app-managed tunnel lifecycle, hardware backend selection, and end-to-end ESP-NOW validation remain pending. These tunnels and DE10 IP are temporary bench configuration, not reboot-ready deployment. No motor commands sent.


## App FPGA / ESP-NOW integration - 8 November 2026

- Project_Car_Dashboard/fpga_link.py now owns encrypted SSH tunnels: laptop ephemeral loopback -> DE10 HPS 127.0.0.1:8765; Pi reverse loopback 18766 -> laptop. Connect deploys agent, starts tunnels, and checks a nonzero known expected hardware result FROM Pi before starting the car agent. Disconnect closes tunnels. Tunnel process loss reports an error, requests stop, and uses existing reconnect logic. No crypto software fallback.
- config.json: car software_crypto=false, allow_model=false, hps_port=18766; fpga enabled with SSH alias project-car-fpga. Station remains SOFTWARE AES-GCM / REAL ESP-NOW on COM8, explicitly labelled; no second FPGA available.
- Live verification: both real ESP32s connected, car FPGA-authenticated RX, TX received authenticated receipts, station verified incoming traffic. Disconnect removed Pi listener18766; Reconnect recreated it and restored traffic. Car remained stopped PWM0. Existing 15 dashboard/autonomy tests passed (pre-existing resource warnings about unclosed test pipes).
- Evidence: Project_Car_Dashboard/results/fpga_live_verification.json, images/fpga_live_dashboard.png, images/fpga_live_messages.png. Screenshots are actual rendered live app UI, not fabricated result panels.
- Open existing Autonomous Project Car shortcut / dashboard launcher: automatic live startup; Connect/Reconnect manages tunnels. Laptop must stay connected to hotspot AND DE10 Ethernet. Keep DE10 current AES image and loopback service running.
- Remaining limitation: DE10 address169.254.152.241 is still temporary; SD boot defaults to original image. Board reboot provisioning/autostart is NOT implemented. The app fails its hardware check if board/service is unavailable. No new FPGA bitstream programmed and no motor movement tests performed.
- Older manual bench tunnels on18765 stopped after app integration; app uses18766.


## Camera / lane improvements - 8 November 2026
- Removed 200ms camera delay and 400ms browser-video coupling. Capture thread uses latest-frame queue (size1), requested MJPEG 640x480/30fps, buffer1; processing/transmission target15fps. Negotiated hardware may differ. Browser independently loads images without overlapping requests. FPS displayed is Pi processed/emitted frame rate.
- Observed live Pi9.4-14FPS, browser12.6 image loads/sec over5seconds (loads may repeat a source frame). Old display limit was at most2.5FPS. Measurement results in Project_Car_Dashboard/results/camera_performance.json; screenshots images/camera_improved_dashboard.png and camera_improved_view.png.
- Lane threshold adapts to contrast; supports dark boundaries on bright floor and bright boundaries on dark floor, and near-parallel boundaries. Retains both-boundary/geometry/contrast checks, stale-frame stop and explicit restart. Tests now18 passing, including dark/dim/parallel lanes and rejection of blank/single-line/glare/low contrast.
- Updated code deployed through app Reconnect. No autonomous movement tested; lane following on actual marked track remains pending. Current room/floor view is not evidence of reliable autonomous driving. Car stayed stopped.


## Camera placement follow-up - 8 November 2026
- Benchmarked detector ON Pi: ~3.5ms/frame (100 frames, 4 vs1 OpenCV threads). Detection is not the primary FPS bottleneck.
- New lower ROI, shallow-angle line support and less restrictive horizontal placement; native camera image retained for overlays rather than upscaling a320x240 analysis image. Video transport480x360/JPEG60, target20FPS, one OpenCV thread. Browser image refresh50ms.
- Actual deployed observation remains9.7-10.6FPS; do NOT claim20FPS achieved or improvement over prior9-14 range.
- 20 tests pass including shallow angle and ignoring upper-scene clutter. Live view still fails both-boundary validation: camera points too high and left marking partially obstructed. Need physically tilt down and clear foreground objects, then validate marked track; no autonomous motion tested.
- Saved actual UI screenshot Project_Car_Dashboard/images/camera_placement_updated.png and results/camera_placement_performance.json. Car remains stopped PWM0.


## Band-based lane curve detector - 8 November 2026
- Replaced Hough straight segments with marking-centre runs across horizontal bands, continuity tracking with bounded gaps, and residual-checked polynomial curves. Both tracks must overlap with plausible widths and straddle camera centre. Fits rendered only within observed joint support. Image-border-clipped runs rejected after identifying a false border track in visual QA. Yellow dots=observed support, green curves=fits.
- Tested captured lane_curve_before.jpg: old detector rejected; new detector correctly overlays visible left/right markings (lane_curve_comparison.jpg). This is processed saved camera evidence, not a GUI screenshot. Live GUI screenshot lane_curves_live_ui.png happened while camera was physically moved and does not demonstrate lane acquisition.
- 23 tests passed including captured real-frame regression, curved/broken markings, border distractor, dim lanes, glare, lane/camera loss and heartbeat stop. Existing test pipe ResourceWarnings remain.
- Live app redeployed via Reconnect; results/lane_curves_live.json shows intermittent valid acquisition around8.4-11.4FPS; car stoppedPWM0 throughout. Camera was moved during inspection; no driving validation or guaranteed reliability claimed. Need fixed-camera track validation before autonomous driving.
- Previous implementation retained only as rollback source in results/autonomy_before_curves.py.


## Ember Drive UI redesign - 8 November 2026
- User delegated naming: app is Ember Drive. White surfaces with orange gradient actions. Car logo extracted unchanged from pp/ITIDA_V2X_Autonomous_Vehicle_Security.pptx media/image5.png into web/car-logo.png.
- Camera centered; manual controls directly below with W/A/S/D keyboard and pointer pad. A=left118deg,D=right70deg; steering release recenters94deg. W/S hold-to-drive and release/Escape stop retained. Manual/Automatic selector at top right; distinct Start lane following action.
- Left rail centered vertically with semantic vehicle/messages/activity SVG icons, selected-link highlighting and scroll tracking. Mobile Disconnect no longer hidden; no horizontal overflow at390px.
- User explicitly cancelled battery display; no battery fields or guessed estimates added. Visible Demo wording replaced with Offline preview; internal demo API remains for isolated software tests.
- Offline Playwright checks passed: keyboard controls, centering, stop, mode selection, navigation, desktop/mobile, disconnect and disabled controls, crypto inspector, no JS errors. Existing23 Python tests passed. Artifacts: images/ember_desktop.png, ember_controls.png, ember_mobile.png; results/ember_ui_checks.json.
- Vehicle was charging/disconnected. No new live hardware validation or motor test. App left disconnected. Use existing shortcut; live mode still uses existing FPGA flow.


## Orange Truck branding - 8 November 2026
User replaced Ember Drive name with Orange Truck. Updated title, heading and footer; generated a flat side-view orange vehicle logo using the presentation car as reference, inside a circular cream/orange badge. Saved project asset web/car-logo.png and adjusted circular display. No control behavior changed.

Logo refinement: replaced car-logo.png with generated orange Cybertruck-style side profile, lower compact rear and circular cream badge. App name remains Orange Truck.


## Automatic recovery fix - 8 November 2026
- User reported moves briefly then stops. Confirmed status Stopped: lane or camera lost while lane_valid had already returned true. Single invalid observation formerly cancelled Automatic permanently.
- Now invalid lane immediately stops motors but retains an armed recovery state for at most2seconds while heartbeat and fresh camera continue. Three consecutive valid frames required to resume. Recovery timeout, stale camera>0.5s, heartbeat loss>0.8s or explicit Stop cancel and require explicit restart. UI shows Paused/reacquiring instead of falsely saying Following lane. This intentionally supersedes previous no-resume-on-any-lane-loss behavior.
- Deduplicated tracking paths so multiple candidate starts on one marking cannot crowd out the opposite boundary.
- 25 tests passed, including zero motor output during recovery, three-frame reacquisition and latched timeout. Deployed via reconnect; last8 sampled states lane_valid true, approx9.7-11.3FPS after startup. No motor movement initiated; physical recovery behavior needs user track trial.
- Evidence results/lane_recovery_live.json, images/lane_recovery_camera.png. Browser must refresh to load revised status wording.


## Exact stopped-position regression - 8 November 2026
User screenshot reproduced failure: left marking only5 tracked bands/16pixel vertical span; old minimum6/20 rejected it, causing recovery timeout. Now5-band tracks accepted only with tighter max residual3px and mean1.5px; longer tracks retain existing thresholds. Both boundaries and shared geometry still required. Screenshot regression added,26 tests pass. Cropped input images/reported_stop_crop.png and processed overlay reported_stop_fixed.png. App reconnect requested deployment; no motion initiated. Physical moving-track success not yet established.


## Sequence-based lane fix - 8 November 2026
- User reported repeated short moves/stops despite screenshot fixes. Collected230 unique camera JPEGs over30seconds while motors stopped; view largely one failed track position, not a validated full moving lap. Prior detector rejected230/230 on replay.
- Root issues: global threshold missed distant/shaded marking pieces; greedy full-track fits invalidated all segments at dash tips; left/right dashes had staggered depth support.
- Added local blackhat/tophat contrast, overlapping polynomial fit windows, duplicate-track suppression, slope/residual validation, and bounded continuation up to8 analysis pixels per side ONLY for already-overlapping observed ranges. Drawing shows fits over measured support, not extrapolation. Geometry checks and both-boundary requirement retained. Side-partitioned candidate comparisons keep Pi processing approx12.2ms/frame on captured sample.
- Replay230/230 valid after fixes; controller dry-run at120ms/frame stayed active without unnecessary stops after3-frame start. No actual motor commands used for replay. Existing failure screenshots and sequence samples added as regressions:28 tests pass.
- Deployed via app reconnect.30 live one-second snapshots all lane_valid=true, around9.7-10.6FPS, allPWM0. Evidence results/lane_sequence_20261108/{capture,baseline,replay_new,controller_dry_run,live_after}.json; screenshot images/lane_sequence_fix_live.png.
- Stops/recovery safety unchanged: immediate stop on invalid lane,3-frame reacquisition within2seconds, otherwise cancel; camera/heartbeat loss cancels. No guarantee across unrecorded routes/lighting; physical continuous-driving trial remains unverified.
