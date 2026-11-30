# Final body and chapter corrections — 18 November 2026

Latest changes: Table 8 uses Table 7 column schema including publication years (restructure_table8.py). Normal body is Times New Roman 12 pt, 1.5 lines, 0 pt before/6 pt after; forced module breaks removed (normalize_body.py). Current architecture is under its own 7.2 Our System Integration heading, outside 7.1 Original Vehicle Design; subsequent Chapter 7 sections shifted by one (final_section_fix.py). Header blue remains #003BA3. These are sequential modifications to the latest Revised file.

# Table header colour — 18 November 2026

User-specified final table header fill is RGB(0,59,163), hex #003BA3, with bold white text. Body rows remain white and regular. This supersedes earlier theme-blue choices.

# Table theme and architecture placement — 18 November 2026

Current Revised DOCX/PDF: all header rows use actual Word Accent 1 #156082 with white bold text; body rows remain white and regular. Table 8 centered like Table 7; outdated counts corrected to 38 datasets/221 Python/183 VHDL. Shared-DE10 architecture moved from former 6.1 into Chapter 7 after original prototype material and before 7.2 Improvements; Chapter 6 sections and figure references renumbered. Builder: book/itida/move_architecture_style.py.

# Table header styling correction — 18 November 2026

User requires blue shading and bold text ONLY in the first header row. All body rows are white with regular-weight text (no alternating blue bands). Applied to latest Revised DOCX/PDF after structural figure replacement. Preserve this in subsequent builders.

# Structural figure replacement — 18 November 2026

Figure 5.14 now compares actual aes128_struct.py module calls with aes128.vhd component instances, including functional scheduling versus clocked control and hardware round selection. Asset: book/itida/figures/revision_20261118/python_vhdl_structure.png. Earlier builders will restore the superseded generic AES-GCM diagram.

# Native waveform and caption fix — 18 November 2026

Latest Revised DOCX/PDF use four verified cropped native ModelSim captures (MixColumns, key expansion, AES-128, AES-GCM), replacing all 14 Python-rendered plots. Short-content tables are centered horizontally and all data cells vertically. Restored Table Caption style to repair List of Tables. Builder: `book/itida/fix_native_waves.py`; snapshot: `backups/20261118_before_native_waves.docx`. Do not run earlier builders alone; they revert this correction.

# Thesis formatting pass — 18 November 2026

Latest Revised DOCX/PDF now include unified light-blue table headers with bold header text only, consistent heading sizes, removed worked example, generated illustrated architecture and Python diagrams, fourteen recorded block waveforms, and original-platform then improvements framing in Chapter 7. Builder for this pass: `book/itida/polish_thesis.py`; input preserved at `book/itida/backups/20261118_before_polish.docx`. The earlier revision builder alone will undo this pass.

# Thesis visual and source revision — 18 November 2026

Latest deliverable: `book/itida/Graduation Project Thesis Revised.docx` and matching PDF. The open original was preserved; revision input is backed up under `book/itida/backups/20261118_before_revision/`. Continue from the Revised copy. Replaced old editor captures with 19 current VHDL listings and individual block symbols; corrected 12 clipped equation paragraphs, replaced the zero-input worked example, updated actual shared-DE10 architecture and module mapping, consolidated repeated descriptions, removed terminal capture and ultrasonic pin details, and made eight sign photographs with action captions. Python validation: 221 checks passed; freshly exported BDF VHDL regression: 183 checks passed. Revision builder: `book/itida/revise_thesis_20261118.py`; source manifest and token audit are under `book/itida/work/`. PPTX remains pending.

# Thesis and NIST update — 18 November 2026

User selected `book/itida/Graduation Project Thesis.docx`. Updated this existing book, preserving the prior content and original backup at `book/itida/backups/20261118_before_update/`. All 12 requested topics are covered; detailed changes: `book/itida/CHANGES_20261118.md`.

Rerun results: published AES Appendix B/C.1 and GCM Example 5 match in project Python and actual BDF-derived VHDL; decryption and altered-tag rejection pass. Freshly regenerated Python ciphertext corpus: 100 x 1,000,000 bits; all 3,100 packets/tags independently match cryptography/OpenSSL. Official NIST STS 2.1.2: 15 families, 188 components, zero failed components. Exact results are in `book/itida/results/nist_summary.json`, `nist_finalAnalysisReport.txt`, and `AES_GCM_Redesign/results/published_vector_comparison.json`. These are software/simulation/statistical results, not NIST certification or a new physical-board NIST run.

Preserved physical DE10/C5G custom 12-case results as historical hardware results. Corrected bridge base versus peripheral address, implemented packet/replay state, current shared DE10 architecture, fixed packet versus streaming profiles, final sensor wiring, and C5G JTAG versus newer UART source. PPTX with NIST tests remains pending. Transmitted latitude/longitude, speed, acceleration and ultrasonic readings remain to be added.

---

# Pending additions — 18 November 2026

To be added:
- Latitude and longitude.
- Speed.
- Acceleration.
- Ultrasonic obstacle readings in transmitted messages.

Not done yet:
- PPTX with NIST tests.
- Book updated in Graduation Project Thesis.docx with NIST tests and all 12 requested topics (18 November 2026).

---

# Direct sign PWM and Automatic selector - 16 November 2026

Speed signs40/60/100/120 now select literal PWM40/60/100/120, replacing percentage-of-selected-speed policy. Signs override selected base PWM; boost capped at sign value. Yellow reduces current target to65%; STOP3s, red latch, freshness and watchdog stops unchanged. Automatic selected PWM accepts1-150 (previously1-80); absolute cap150 unchanged. Forward and reverse use policy target. Firmware unchanged. 18 traffic/dashboard tests passed, including exact sign output and150/151 validation. Reconnect initiated to deploy Pi modules; physical driving not tested.

---

# All five sensors enabled, corrected wiring - 16 November 2026

User reports right-front/right-rear/rear working, then connected left sensors and requested enabling. Final wiring: CH1 left-front D8/A0; CH2 left-rear D9/A3; CH3 right-front D10/A1; CH4 right-rear D11/A2; CH5 rear D12/A4 (TRIG/ECHO). D13 relay unchanged. Supersedes all previous mappings. All five initialized/sampled; left GUI zones and selectors enabled, versioned default mapping. Arduino compiled9380bytes and flash verified9380bytes after upload. Reconnect requested, no motor commands. Live verification saved results/ultrasonics_20261116/all_five_enabled.json; GUI capture images/parking_all_five_enabled.png. Physical response of newly connected left sensors remains to validate with targets.

---

# User-corrected right/rear wiring deployed - 16 November 2026

Supersedes earlier five-position wiring. Right-front CH3 TRIG D10 / ECHO A1; right-rear CH4 TRIG D11 / ECHO A2; rear CH5 D12 / A4 unchanged. Left channels1/2 disabled: not initialized or triggered, avoids A1 conflict. GUI left zones display Disabled, selectors disabled, active mapping CH3/4/5. D13 relay unchanged.
Arduino compiled9266bytes and uploaded via Pi avrdude; all9266bytes flash verified. Reconnected dashboard. Live capture results/ultrasonics_20261116/right_rear_new_pins.json. No motor commands issued. Physical target-response validation still needed.

---

# Sensor swap check - 16 November 2026

After requesting left-rear sensor on known-working CH1 wiring, user said check (exact physical swap not independently verified). CH1 no echo in all 12 fresh samples; CH2/3/4 also no echo; CH5/rear returned59 cm in final two samples. Dashboard connected. Saved results/ultrasonics_20261116/swap_check.json. If swap was performed as requested, suspect sensor or its immediate connector/power rather than GUI; confirm by restoring original working sensor to same CH1 wiring before concluding hardware fault.

---

# Direct Arduino sensor diagnostic - 16 November 2026

User reports left-front AND rear work; other three fail. Dashboard disconnected to release serial; direct exclusive /dev/ttyACM0 capture with stop command showed CH1 12-13 cm, CH2-5 -1 across ~6 seconds. Rear response not reproduced in this capture (does not disprove user's earlier observation). Raw record: Project_Car_Dashboard/results/ultrasonics_20261116/raw_after_rewire.json. GUI/agent do not cause these missing echoes; actual Arduino reports them. Firmware initializes and samples all five defined pins. No proven firmware defect or hardware failure yet. Dashboard reconnect requested after serial closed. Next isolation: with power OFF, swap left-rear sensor onto known-working left-front wiring, including known-working power/ground; retest stationary with target. Do not change pins blindly or claim fixed.

---

# Five-sensor GUI reconnected/deployed - 16 November 2026

Pi reachable again; dashboard startup deployed agent, local/remote agent.py SHA256 match. Live phase connected, camera ~8 FPS, Arduino guarded/stopped PWM0. Existing uploaded five-channel sampler supplies fresh reports; no firmware reflash required for unchanged pin assignments. CH1/left-front reads13 cm; CH2-5 report no echo in eight samples. This is not verification of all five sensors. GUI uses new five-position map; actual screenshot Project_Car_Dashboard/images/parking_five_live.png. State saved results/ultrasonics_20261116/after_rewire_connected.json. Communications plaintext (FPGA unavailable); do not claim encryption active. No motor test issued.

---

# Five sensors connected by user - 16 November 2026

User clarified FIVE sensors connected: four sides plus one rear. GUI mapping CH1 left-front, CH2 left-rear, CH3 right-front, CH4 right-rear, CH5 rear. Existing uploaded five-channel Arduino sampler already uses corresponding D8-D12/A0-A4 pins; no functional firmware change required for this rewiring. Added position comments to local firmware. D13 relay unchanged.
Reconnect retried: uav.local fails resolution and last known Pi 172.22.77.21 port22 times out. Live verification after rewiring is pending; no new upload or successful sensor test claimed. Auto-reconnect requested.

---

# New five-sensor wiring / GUI - 16 November 2026

User chose four side sensors and ONE rear sensor; sixth omitted, D13 relay retained. New intended wiring supersedes all older experimental mappings: left-front TRIG8/ECHO A0 (CH1); left-rear TRIG9/ECHO A1 (CH2); right-front TRIG10/ECHO A2 (CH3); right-rear TRIG11/ECHO A3 (CH4); rear TRIG12/ECHO A4 (CH5). Standard HC-SR04 VCC regulated5V, common Arduino GND. User reports four side sensors connected; rear connection and live verification pending.
GUI now shows exactly five zones, no front bumper sensor, one rear zone. Versioned browser mapping defaults prevent old mappings overriding new wiring. Existing five-channel firmware pin definitions already match; no firmware change needed. These are intended connections, NOT new hardware-test results. Sensor troubleshooting remains TODO.

---

# Current request - sensor work deferred, reconnect GUI - 16 November 2026

- User asked to leave ultrasonic investigation for later. TODO: verify sensor wiring/power/readout, confirm all five positions, and validate distance stability. Only left-rear/CH3 has a position assignment from current tests; do not claim five working sensors. No more sensor tests until resumed.
- Dashboard running at http://127.0.0.1:8091; reconnect requested. Pi hostname uav.local currently fails resolution; checking last recorded address. Auto-reconnect enabled. Connection remains unverified until live state returns.

---

# Five-position sensor test complete - 16 November 2026

- Rear object at approximately 10 cm: no matching nearby response in 12 samples. CH1 177-192 cm or no echo; CH3 175-185 cm or no echo; CH2/4/5 no echo. Saved results/ultrasonics_20261116/rear_isolated_object.json under Project_Car_Dashboard.
- Only left-rear has a position assignment (CH3) from isolated-object/removal/comparison tests; distance stability remains poor. Other four positions unassigned. Five working sensors have NOT been verified.
- Reviewed current firmware setup/sampling and original CarController pin definitions: both use TRIG D8-D12 / ECHO A0-A4; current setup configures all five. No definite software cause established by inspection. Actual wiring/power and independent pulse measurement remain to check. Do not infer broken sensors from no echo.
- No motor commands issued. User can remove object; further repetitive position tests are not useful until readout/wiring is diagnosed.

---

# Sensor mapping update - 16 November 2026

- Channel 3 = LEFT-REAR (TRIG D10 / ECHO A2), supported by isolated object detection (11-38 cm), removal (12 no-echo readings), and isolated left-front comparison (12 no-echo readings on Channel 3). Earlier left-front assignment is superseded. Default left-rear mapping installed in web/app.js; existing manual browser mappings are preserved.
- Left-front did not detect the nearby test object; remains unmapped. Channel 1 read distant objects around 118-120 cm; channels 2/4/5 reported no echo. Do not claim these sensors are broken without wiring/readout checks.
- Right-rear isolated object test: no nearby detection in 12 samples. Channel 1 = 177-192 cm or no echo; channels 2/3/4/5 no echo. Right-rear remains unmapped. Record: Project_Car_Dashboard/results/ultrasonics_20261116/right_rear_isolated_object.json. Next: rear sensor; then investigate sampling/wiring for unresponsive channels rather than assuming broken sensors.
- Right-front isolated object test: no nearby detection in 12 samples. Channel 1 = 177-179 cm, Channel 3 = 85-93 cm, channels 2/4/5 no echo. Position remains unmapped; no hardware-failure conclusion. Record: Project_Car_Dashboard/results/ultrasonics_20261116/right_front_isolated_object.json.
- Latest record: Project_Car_Dashboard/results/ultrasonics_20261116/left_front_isolated_object.json. No motor commands issued. Next: identify right-front, right-rear and rear.

---

# Parking sensors and manual layout - 16 November 2026

- Deployed larger camera, compact left speed/steering controls, centred WASD, and right orange truck top view with six sensor positions. Actual GUI screenshot: Project_Car_Dashboard/images/parking_controls.png.
- Arduino firmware now samples five channels sequentially without blocking command handling; RANGE messages flow through Pi agent to dashboard. Uploaded and verified 9380-byte firmware; original flash backup on Pi: /home/uav/grad/project-car-backups/before-ultrasonics-20261116.hex.
- Valid distances: green >60 cm, yellow 26-60 cm, red <=25 cm. Missing/stale/no echo grey. Display only; no obstacle braking added. Sixth front sensor unavailable; wiring not guessed.
- Position mapping remains UNCONFIRMED: Channel 3 (TRIG D10 / ECHO A2) responded during BOTH left-front and left-rear hand tests. Earlier left-front assignment was premature; default mapping removed. Possible overlapping field of view/body detection; requires isolated test. Channel 1 stayed around 112 cm during left-rear test. Record: Project_Car_Dashboard/results/ultrasonics_20261116/left_rear_hand.json. Channels 2/4/5 report no echo; Channel 1 intermittent distant readings. This does not establish hardware failure.
- Hand-test records: Project_Car_Dashboard/results/ultrasonics_20261116/left_front_moving_hand.json and left_front_hand_removed.json. Car remained stopped; no motor commands.
- Isolated left-rear object test: Channel 3 measured 11-38 cm with object present; after removal it reported no echo in all 12 samples. Channel 1 remained distant (118-179 cm); channels 2/4/5 no echo. Left-rear is a candidate, not yet assigned because earlier left-front test also affected Channel 3. Pending isolated left-front comparison. Records: left_rear_isolated_object.json and left_rear_object_removed.json under results/ultrasonics_20261116.
- Validation: 12 ultrasonic/dashboard tests passed; desktop/mobile layout, distance colours and stale handling checked, no browser errors. Pending: hand-map left-rear, right-front, right-rear and rear; investigate channels with no echo. No confirmed default position mapping is installed.

---

# FPGA optional for driving / plaintext ESP mode - 16 November 2026

User explicitly requested that missing DE10 lock only encryption, allow car operation and normal ESP communication, and display “Connection not secure” in 03 / COMMUNICATIONS. This supersedes earlier requirements to block the entire car connection when FPGA checks fail.

- server.py now catches initial FPGA-check failure, starts the Pi car/camera/sign agent in explicit plaintext communication mode, and gives the station the same mode. Loss of a previously connected FPGA tunnel or a periodic hardware-crypto failure switches radio mode without issuing motor commands or restarting the car agent. Reconnect retries and verifies FPGA before returning to encrypted mode. No hidden software-encryption substitute on the car.
- v2x/plaintext.py uses the existing 80-byte ESP envelope with distinct plaintext kinds 129/130/131 (secure kinds remain 1/2/3), key ID 0, plaintext body and 16 reserved zero bytes. These zeros are NOT a tag. Secure parser rejects plaintext kinds; plaintext parser rejects secure frames. Does not read keys or use/modify AES replay state. Basic freshness/duplicate checks are NOT authentication. Received telemetry never controls motors.
- Both agents label plaintext “Not authenticated”; receipt is “Unverified receipt”; ciphertext/tag/AAD are empty. Firmware forwards the same V2X1/version1 envelope; no firmware change was needed. Actual peer reception remains unverified because station COM8 is absent.
- GUI has centred orange “Connection not secure” notice, ENCRYPTION LOCKED badge, Send unencrypted action, and separate radio/security status. Actual rendered live screenshot: Project_Car_Dashboard/images/communications_not_secure.png.
- Deployed and local dashboard restarted. Live: phase connected, no global error, Arduino guarded and stopped PWM0, camera around 8 FPS, sign worker fresh, car ESP /dev/ttyUSB0 connected and QUEUED plaintext messages. Station unavailable on COM8. No driving test or successful radio delivery claimed.
- Tests: 19 traffic/plaintext/dashboard tests initially passed; added FPGA-loss radio-only regression, then final 13 plaintext/dashboard tests passed. All 16 existing V2X tests passed. JS syntax and live browser checks passed with no page errors. Live state saved in Project_Car_Dashboard/results/plaintext_20261116/live_state.json.
- Pending: connect station ESP for two-way plaintext/receipt checks; restore DE10 and verify secure reconnect and secure-to-plaintext transition with real radio traffic. Sign/traffic physical acceptance remains pending.

---

# Sign update deployed to Pi - 16 November 2026

- Pi reachable again. Updated agent.py, autonomy.py, traffic.py, sign_detector.py and sign_models deployed through the updated dashboard connection flow. SHA256 hashes of all four Python files match local source.
- Existing Pi OpenVINO 2026.2.1 loaded both models successfully; no runtime installation needed. All eight reference photos recognized correctly ON THE PI. Warm inference approximately 0.14-0.16 s/image, first image 0.265 s; this is saved-photo inference, not simultaneous live-camera/lane throughput.
- Results: Project_Car_Dashboard/results/signs_20261116/pi_deployment.json.
- Dashboard car-agent startup remains blocked by DE10 SSH timeout at 169.254.152.241. No DE10 USB serial port detected (only Bluetooth COM3/COM4). No hardware check bypass, no motor commands, no live driving/sign acceptance test. Local dashboard server is running with updated code.
- Supersedes earlier “not deployed/Pi unreachable” statements below. Physical sign response and real camera range remain pending.

---

# Traffic-sign integration - 16 November 2026

Supersedes the earlier lane-only description for LOCAL SOURCE. Not yet deployed/validated on the Pi: uav.local failed to resolve; no motors operated.

- Added traffic.py, sign_detector.py, sign_models/ and test_traffic.py; integrated agent, autonomy, server deployment and GUI status.
- STOP holds three seconds then checks lane before resuming, without repeatedly stopping for the same continuously visible prop. Red latches until confirmed green; yellow reduces PWM. Signs 40/60/100/120 use relative PWM levels 70/80/90/100 percent of the operator setting (not km/h; physical calibration pending).
- Sign holds override automatic reverse/stall boosts. Freshness/heartbeat checks remain. Detector failure/staleness inhibits Automatic; inference has its own latest-frame worker.
- Original models recognized seven of eight supplied photos; added geometric feature matching for the handwritten white STOP prop. All eight reference photos now recognized; ten sampled lane-only frames had no sign detections. This is not a generalization or moving-camera accuracy claim.
- 65 tests passed; final traffic/dashboard rerun 16 passed; syntax checks passed. Existing test-pipe ResourceWarnings remain. Annotated inference outputs and JSON: Project_Car_Dashboard/results/signs_20261116/.
- Deployment/runtime performance, live recognition distance, and speed calibration remain pending. Read Project_Car_Dashboard/SIGN_RECOGNITION.md before continuing. Restart the local dashboard server before using its updated Reconnect deployment.

---

# Current handoff - 16 November 2026 (Africa/Cairo)

This section supersedes conflicting historical entries below. It reflects a local source and saved-results review, not a fresh deployment or hardware test. No code was modified, tests rerun, or motor commands issued for this update.

## 1. Car autonomy: current implementation
- `Project_Car_Dashboard/autonomy.py` uses marking INNER EDGES, including border-clipped markings, local contrast, and calibrated lane geometry. Calibration is from the 12 November straight-track snapshot, refitted on inner edges: yh=115.85, xv=171.02, k=3.669, c0=0.0248, f=115 (estimated). Camera repositioning requires rechecking calibration.
- Steering aims the front wheels at a lane-centre target, with smoothing, integral correction, maximum 8-degree command steps, and servo range 64-124 (centre 94). Current STEER_GAIN=0.9 and LOOKAHEAD=0.6 lane widths. Body-clearance compensation shifts the front toward the outside of a bend, capped at 0.2 lane widths, to reduce rear-wheel/body corner cutting.
- Single-boundary continuation is now up to 60 seconds since the last two-boundary reference, with side/continuity checks. Initial takeover requires a recent reference (1.5 seconds); frame-to-frame boundary movement is limited to 0.2 lane widths. This supersedes older 1.5/10-second continuation descriptions. Reverse recovery refreshes the reference time.
- Turning adds motor power. A stall heuristic based on little change in lane measurements adds PWM in steps, capped at +45; total commanded Automatic PWM is capped at 150. This is a visual heuristic, not measured wheel speed or confirmed stall detection.
- Automatic can now reverse-and-retry after lane loss or a boundary directly ahead, after sufficient prior drive commands: reverse for 2 seconds at 1.3 times selected PWM (subject to the cap), opposite steering, maximum 3 attempts in 40 seconds. It stops and checks the lane again afterward; three stable observations of the same single boundary can permit re-entry. This supersedes older claims that lane loss always only stops/reacquires without reversing.
- Explicit start remains required. Camera freshness (0.5 seconds), app heartbeat (0.8 seconds), Stop, command freshness and Arduino watchdog checks remain. No obstacle detection or rear-clearance sensing is implemented; reverse recovery is not obstacle-aware.
- `agent.py`/`server.py` record specific stop causes, drive traces, and saved raw/overlay frames. Clock-offset samples are refreshed over the live agent connection every 15 seconds. `lane_sim.py` models steering and body clearance; simulated laps do not prove physical reliability.

## 2. Car validation and rollback
- Historical notes report the 14 November 12:15 run as nearly a complete lap and called “perfect” by the user; rear/body corner cutting remained visible. Preserved baseline: `Project_Car_Dashboard/results/backups/working_20261114_1215/`.
- `restore_working_version.cmd` restores autonomy.py, test_autonomy.py and lane_sim.py from that baseline. It does not deploy by itself; app Reconnect copies the code to the Pi.
- Current body-clearance adjustment is later than that baseline and remains pending physical validation. Historical notes report 58 passing tests (49 autonomy, 9 dashboard); this update did not rerun them or establish the currently deployed Pi file hashes.

## 3. DE10 and dashboard connection
- Dashboard still uses `fpga_link.py`: Pi -> laptop-managed SSH tunnels -> DE10 HPS -> physical FPGA. No automatic software crypto fallback. Station remains software crypto pending integration of a second hardware endpoint.
- `restore_de10.py` loads the Linux kernel before FPGA programming, then boots the matching setup, starts the HPS encryption service, disables NetworkManager management of eth0 for that runtime, and restores 169.254.152.241/16. The setup is still temporary and must be restored after power loss; persistent boot/flash configuration is not complete.
- Last recorded troubleshooting session restored the DE10 and obtained dashboard connected, live camera around 10 FPS, Arduino stopped at PWM 0. A later state retained “Periodic message failed: timed out” while further ESP QUEUED events continued; station COM8 was missing. These are unresolved observations, not proof of a current outage or a fully repaired end-to-end link. Recheck live state before continuing.
- Laptop pairing exists; private enrollment material stays outside public project archives. HPS SSH authorization is separate.

## 4. Second FPGA: C5G source is newer than its guide
- Board is Terasic Cyclone V GX Starter Kit (5CGXFC5C6F27C7), with NO HPS. Project: `C5G/aes_gcm_c5g`. Do not assume DE10 Linux/HPS deployment applies to it.
- Current `rtl/aes_c5g_top.vhd` includes BOTH JTAG register access and `uart_reg_bridge.vhd`, an external 50 MHz clock, and LEDs. QSF assigns clock R20, UART RX M9/TX L9, and LED pins. Older guide/notes describing an internal oscillator, no board pins and no UART describe the earlier JTAG-only build, not current source.
- UART protocol: 115200 8N1; W + register address byte + 4 big-endian bytes returns K; R + register address byte returns 4 big-endian bytes. `software/fpga_uart_adapter.py` presents the same JSON crypto interface as the DE10 adapter, requires the expected peripheral ID, and has no software crypto fallback. `tools/check_uart.py` runs the 12 custom integration cases.
- Saved `results/board_checks.json` records 12/12 passing custom JTAG cases with peripheral ID AE5C0001. No `results/uart_checks.json` was found during review: UART source existence is NOT a verified Pi-to-C5G link. Dashboard integration, current programmed-image identity, confirmed physical UART operation, and persistent power-up image remain to be verified/completed.
- Saved `results/packet_cycles_sim.log` reports MMIO encryption, verified decryption, bad-tag rejection and reuse passing (709 busy cycles for accepted operations; 707 for the recorded rejection). This is simulation, not a UART hardware result.
- Earlier resource/timing/power numbers in GUIDE.md belong to the documented build; do not automatically attribute them to later UART source changes. Power estimates are not measured board power.
- Type requirement discrepancy: current C5G source contains `natural` generics and `unsigned` signals despite the earlier request for std_logic/std_logic_vector definitions. Review project-owned definitions versus vendor component interfaces before claiming compliance; no types were changed in this update.

## 5. Next work
1. Recheck dashboard, Pi, DE10 service/tunnels and station ESP port; resolve any active communication errors without bypassing the FPGA requirement.
2. Confirm which autonomy revision is actually deployed, then validate current body-clearance, single-boundary and reverse behavior on the physical track with suitable clearance; preserve the known baseline.
3. Validate C5G UART wiring and hardware transactions, connect the intended host, and integrate the second FPGA path. Do not label software station crypto as hardware.
4. Finish persistent FPGA/network/service startup, published-vector hardware checks and end-to-end acceptance. Saved custom integration passes are distinct from published NIST vector testing/certification.
5. Bring C5G GUIDE.md and other older documentation into agreement when that subsystem is next updated. Historical sections below are retained for provenance, not current operating instructions.

---

# Latest pairing update - 12 November 2026
Automatic first-launch laptop pairing is implemented and deployed on Pi uav.local. Read Project_Car_Dashboard/PAIRING.md. Private token/certificate bundle is outside Grad2 in the Windows user LocalAppData/OrangeTruck directory. Never put it in public handoff ZIPs. New laptops need the private setup kit once; no Pi password or old SSH private key is needed. Fresh-key enrollment and pinned SSH tested; 28 dashboard tests passed. Cron boot start installed but reboot not tested. HPS authentication remains separate. No motors operated.

# Project handoff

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


Updated: 2026-11-08 (Africa/Cairo). This is the current handoff; older progress notes in PROJECT_CONTEXT.md are historical when they conflict with this file.

## Latest DE10 hardware result - 2026-11-08

**Local HPS-to-FPGA AES-GCM is now verified on the physical DE10-Standard.** Project: DE10/aes_gcm_hps. USB-Blaster and COM5 UART work. The correct card is SD64G (64 GB), Ubuntu 16.04.2, Python 3.5.2. The other 32 GB CBADS card boots Poky/OpenCL and is not this setup. Power off before card changes.

- Reused the working HPS platform/pinout and actual AES/GCM BDFs; added std_logic/std_logic_vector VHDL MMIO registers and HPS Python adapter.
- Fixed packet profile: AES128, IV96, AAD32 bytes, payload32 bytes, tag128. Register base FF210000, ID AE5C0001. See DE10/aes_gcm_hps/README.md for register map.
- Simulation passed. Quartus: zero errors, 821 warnings (inherited HPS constraints/pins and unused LEDs), 2938 ALMs (7%); all reported slacks positive, minimum 0.077 ns. HPS peripheral-clock warnings remain; not full sign-off of every peripheral.
- Compressed image transferred with SHA256 verification; one-time U-Boot load and matching bridge_test.dtb boot succeeded.
- 12 physical encryption/decryption/bad-tag tests passed via MMIO; the same 12 passed again through the hardware-only RPC service. Project Python model and independent cryptography agree. These are custom nonzero fixed-packet integration cases; original published core-vector evidence remains distinct.
- Service currently running at HPS loopback 127.0.0.1:8765, /home/root/project_crypto, using executable /home/root/fpga_adapter.py. No software fallback. Python 3.5 compatibility and LF executable shebang corrected; 16 V2X tests pass.
- Original boot hashes unchanged; new aes_hps.rbf is an extra file. No saveenv/permanent boot change. Normal reboot restores the original demo; must load AES image/DTB before MMIO tests and restart service afterward. Wrong-image MMIO can stall the board.
- Superseded by current status above: Pi-to-HPS app-managed tunnels and car FPGA backend are now verified over real ESP-NOW. Only the station second-FPGA integration remains pending.
- Clear source/result images: DE10/aes_gcm_hps/images/index.html. Actual logs: results/hardware_checks.log, hardware_rpc_checks.log, boot_aes.log, boot_preservation.json. Images are rendered actual code/logs, not claimed vendor-GUI screenshots.

## Start here

- Workspace: Grad2. Desktop shortcut: **Autonomous Project Car**. It starts the local server and connects the Pi and station automatically. Current URL: http://127.0.0.1:8091. Older 8088/8089/8090 servers may still exist; do not use their tabs or reconnect them.
- User wants English replies, app-driven operation without shell commands, pure black surfaces with orange-to-orange gradients, and clear current screenshots cropped to relevant content.
- SSH alias `autonomous-project-car` -> `uav.local`, user `uav`. Retain existing authentication; no credentials belong in handoff/screenshots.
- Pi agent directory `/home/uav/grad/project-car-dashboard`; interpreter `/home/uav/grad/venv/bin/python`.
- Arduino `/dev/ttyACM0`; car ESP `/dev/ttyUSB0`; station ESP COM8 on this laptop. Recheck ports after USB changes.

## Car control and app

### Verified

- Arduino watchdog firmware uploaded and flash verified; matching V2X_Bridge firmware uploaded to both ESPs after backups.
- User confirmed both driven wheels physically moved and stopped during raised-wheel testing earlier in the session.
- Steering initially did not move. After user powered the car, the user confirmed physical steering during 79 -> 109 -> 94 degree test. Center is 94; configured range is 60-130.
- Later forward/reverse issue: browser command numbers could become older than assistant stop commands. Fixed app.js to use max(Date.now(), previous + 1). Arduino then acknowledged forward/reverse at PWM50. Physical confirmation of that specific later retest was not received.
- Held manual driving, release/Stop/Escape, steering/center, camera and reconnect were exercised. PWM is commanded output, not measured speed.
- Lights remained on and did not visibly respond. User requested removal: light control removed from GUI. Relay wiring/power cause is unresolved; do not claim repaired.
- Real ESP-NOW transport with software AES-GCM, authenticated messages and receipts passed both directions. Missing sensor fields remain unavailable; PWM is never fabricated into road speed.

### Automatic: implemented, physical acceptance pending

- Select Automatic, choose 1-80 PWM, then explicitly press Start automatic. Selection alone does not move the car. Start requires three valid frames containing two lane boundaries.
- `autonomy.py` is a NEW OpenCV white-lane detector and lane-following controller, not the original full autonomous stack. It shares dashboard camera and Arduino ownership; old main.py must not run concurrently.
- Requires two visible white boundaries on a dark marked track. Current room/table view was rejected. Geometry checks cannot prove that arbitrary scenery is a safe road.
- Stop on lane loss, camera age >0.5 seconds, app heartbeat gap >0.8 seconds, Stop/Escape, switching to Manual or browser losing focus. No automatic restart after loss/reconnect. Pi drive lease 450ms and Arduino watchdog 600ms remain active.
- Six automatic unit tests plus nine dashboard backend tests passed. Browser tests and deployed Pi no-motion checks passed. NO physical autonomous track run was performed.
- No obstacle avoidance, traffic-sign response, parking integration, or measured wheel-speed feedback. Initial 80-PWM limit is not a validated safe road speed. Camera alignment and steering polarity/gain need track calibration.

### Relevant files

| Path | Purpose |
|---|---|
| Project_Car_Dashboard/launch.py | Desktop launch, current port 8091, automatic connection |
| Project_Car_Dashboard/server.py | Local API, SSH deployment, station companion lifecycle |
| Project_Car_Dashboard/agent.py | Pi Arduino/camera/radio owner, Automatic integration |
| Project_Car_Dashboard/autonomy.py | Lane detection, explicit-start controller and stop conditions |
| Project_Car_Dashboard/web/ | Manual/Automatic UI, no light button, held control and heartbeat |
| Project_Car_Dashboard/firmware/CarDashboardController/ | Uploaded Arduino watchdog variant |
| Project_Car_Dashboard/test_autonomy.py | Synthetic lane and stop/timeout tests |
| Project_Car_Dashboard/test_dashboard.py | Backend and browser tests |
| Project_Car_Dashboard/results/ | Firmware logs, motor_hardware_checks.json, live_app_checks.json, automatic_live_checks.json |
| Project_Car_Dashboard/images/index.html | Current screenshots; live_automatic_controls.png shows deployed Automatic UI |
| car control/ | Original car stack retained; do not launch alongside dashboard |

## Encryption and communication

- Intended final path: Pi -> HPS -> FPGA AES-128-GCM -> HPS -> Pi -> ESP-NOW -> station ESP -> HPS/FPGA verification/decryption. Bidirectional communication. Station has no Pi; exact final station hardware remains partly undecided.
- DE10-Standard is the car-side FPGA target. The local physical FPGA/HPS adapter and board tests now pass; Pi networking and full-system hardware-backend integration remain pending.
- AES_GCM_Redesign contains modular RTL, matching Python model, Quartus block design and simulations. Published AES-128/GCM vector comparisons were recorded as passing earlier. This handoff update did not rerun those simulations; preserve provenance and do not count obsolete results as current RTL validation.
- User requires std_logic/std_logic_vector variable definitions instead of natural in VHDL, clear complete block port images, code and simulation screenshots, and published test vectors with matching Python/VHDL results.
- V2X_Communication defines the 80-byte awareness/hazard/receipt packet: 32-byte authenticated header + 32-byte ciphertext + 16-byte tag. It is a project demo format, not a claim of certified V2X protocol compliance.
- Current crypto runs in SOFTWARE on Pi/laptop, explicitly labelled in the UI. Do not call it hardware FPGA encryption. The two ESPs provide real radio transport.
- Private pair key and durable SQLite sequence/replay states are provisioned. Never overwrite/reset state under the same key. Never publish key contents. SSH connection measures clock offset for freshness checks; final time synchronization still needs deployment validation.

## Remaining work, in order

1. **Physical marked-track Automatic validation:** camera placement, correct steering direction, PWM needed under load, corner following, lane-loss stop, Stop/Escape, focus/link loss, and no unintended restart. Record actual observations separately from Arduino acknowledgements. Current motors are not to be started merely to update documentation.
2. **Vehicle sensing and richer autonomy:** decide/integrate obstacle sensing and traffic/sign behavior if required for the final demonstration; connect real available telemetry rather than placeholders. Lights are outside current UI scope unless user reopens the issue.
3. **Pi-to-HPS hardware service integration:** DE10 build, MMIO adapter and physical packet tests are complete. Connect Pi/HPS networking and SSH tunnel; validate freshness and durable state, then explicitly switch the dashboard from software to hardware. Keep original published-vector/core evidence distinct from new fixed-packet physical cases.
4. **Final receiving station:** select HPS-equipped board, move station service from laptop bench host to HPS, integrate its FPGA verification/decryption and return traffic. No Pi at station.
5. **Complete physical end-to-end acceptance:** real telemetry -> both hardware crypto endpoints -> real ESP-NOW; corrupted tags, replay, timeouts, reconnect, key/state persistence, power-cycle recovery, latency and throughput. Existing software/radio passes do not substitute for this.
6. **Final evidence and thesis:** update current code/block/simulation/hardware screenshots and measured results in book/itida/Graduation Project Thesis.docx. Keep placeholders for anything not measured. Current docs must distinguish original full autonomy, new lane-only mode, software crypto and FPGA crypto.

## Engineering follow-ups

- Retire superseded dashboard server instances through a controlled app shutdown; use 8091 meanwhile. Earlier automatic review rejected a process-stop command, so do not blindly kill unrelated Python processes.
- Add a clean in-app restart/update route to avoid accumulating local ports during development.
- Extend regression coverage to multi-tab command ordering and start/heartbeat/stop races, plus hardware power/USB reconnection. Existing tests pass but do not establish physical safety.
- Keep pictures, hashes and index synchronized when regenerating screenshots. Do not use image generation to fabricate simulation or hardware evidence.


### Actual GUI evidence — 2026-11-08
- Actual cropped ModelSim waveform/transcript, Quartus report, and live hardware serial-terminal screenshots: `DE10/aes_gcm_hps/images/gui/index.html`. These supersede the earlier rendered-log images for presentation use.
- ModelSim MMIO testbench rerun passed; all 12 hardware RPC cases rerun on COM5 passed (`results/gui_uart_rpc.log`).
- GUI synthesis/fitter rerun succeeded (0 errors, 460 warnings, 2,938 ALMs). Quartus GUI crashed after reporting completion; reopened saved report successfully. This was not a new full assembler/timing run or a new deployment; original deployed RBF remains unchanged. Saved rerun report: `results/gui_fitter_flow.rpt`.


### Expanded GUI results — 2026-11-08
- Gallery now includes actual ModelSim full key/IV/AAD/plaintext/ciphertext/tag/auth/done at 16639 ns, plus streaming interface. Virtual AAD/plaintext display slices are computed from actual input register; no HDL behavior changed. GUI scripts: gui_core_io.do and gui_complete_io.do. Custom integration vector, not a published standard vector.
- Quartus resource report: combinational ALUTs for logic 3726; route-through ALUTs 967 separately; ALMs needed 2938 (7%), placed ALMs 3606 (9%); 4152 logic + 226 I/O registers = 4378. Integrated design, not isolated AES.
- Ran Power Analyzer through GUI: 584.84 mW total estimate (126.96 dynamic, 412.27 static, 45.61 I/O). LOW confidence, default vectorless activity, 12.5% input toggle assumption, HPS power disabled. Not measured board power.
- Ran timing analysis through GUI (triggered prerequisite synthesis/fitter). 0 errors, 819 cumulative warnings through timing; warnings not fixed. CLOCK_50 setup9.921ns/hold0.141ns, overall minhold0.077ns; slow85C Fmax99.22MHz. Deployed clock remains50MHz. Constraints require review before sign-off.
- New GUI figures are in images/gui; original deployed RBF was not regenerated or reprogrammed.


## Ethernet connection verified — 8 November 2026

- Laptop Ethernet physical link: 1 Gbps, automatic address 169.254.152.240/16.
- DE10 eth0 has carrier; assigned temporary address 169.254.152.241/16 through USB serial. This address is NOT persistent across reboot and depends on the current laptop subnet. Wi-Fi configuration was not changed.
- SSH alias `project-car-fpga` configured on laptop with a dedicated public key. Board SSH host key obtained via trusted USB serial and pinned in a separate known-hosts file. No passwords or private keys stored in the project.
- `DE10/aes_gcm_hps/tools/verify_ethernet.py` creates a temporary loopback SSH tunnel, runs 12 encryption/decryption/bad-tag cases on the physical FPGA, requires backend=fpga and exact expected results, then closes the tunnel. All 12 passed. Results: `results/ethernet_rpc.json`; actual terminal screenshot: `images/gui/ethernet_rpc_terminal.png`.
- HPS service remains loopback-only (127.0.0.1:8765). No public crypto listener or software fallback was enabled. Deployed FPGA image unchanged.
- Pi `uav.local` still failed hostname resolution. Pi-to-HPS and dashboard hardware crypto are NOT yet integrated. Need Pi reachable on hotspot; laptop can then provide an authenticated tunnel between hotspot and Ethernet.
- This test uses custom nonzero integration vectors, not the separate published AES/GCM standard-vector suite.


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


## Automatic-mode stop diagnostics - 12 November 2026 (in progress)
- Live state at start of session: dashboard on 127.0.0.1:8091 in auto-reconnect loop. Pi SSH and agent install succeed; every attempt fails at "FPGA SSH tunnel failed; check DE10 Ethernet and Pi connection". This is a connection prerequisite failure, not an autonomy failure. No hardware-check bypass or software fallback added. No motor commands issued.
- Static review found the stop paths had no recorded cause: invalid lane (pause, 2 s timeout), stale camera >0.5 s, heartbeat lease >0.8 s, any command exception (including "Expired automatic control", which compares laptop and Pi wall clocks with a 1 s limit), any manual/stop message from the browser (including window blur, hidden tab, and W/S/Escape key-up), Arduino link failure and agent shutdown. Arduino firmware watchdog is 600 ms; ultrasonic code exists but is not used in loop() (no obstacle stop source).
- Added instrumentation only; safety behaviour unchanged: Autopilot.events records start/pause/resume/stop with exact reason, run time, frame age, lease age, lane validity and reason, steering, support, PWM and commands sent. Agent writes logs/autonomy_events.jsonl on the Pi and, on every pause/stop, saves the last 40 raw and overlay frames plus frames.json/event.json to logs/run_<time>_<kind>/ (background thread so it cannot delay the control loop). Clock-skew and command errors now include the actual value/message. Browser stop messages carry their cause (Stop button, window lost focus, tab hidden, heartbeat failure). Server records auto_event lines in results/autonomy_events.jsonl (needs dashboard server restart to load new server.py).
- Originals backed up in results/backups/*.20261112. New StopReasonTests pass; detector tests that need image fixtures were not rerun in this environment yet.
- Pending: restore DE10 connection, run full test suite on the laptop, live stationary capture, then supervised low-speed bounded runs with the user present.
- 13:08 diagnostics (results/diag_fpga.txt, via diag_fpga.cmd): laptop Ethernet up at 169.254.152.240, DE10 169.254.152.241 "Destination host unreachable" with no ARP entry, so the HPS is not on the link (not a key problem). Pi reachable, throttled=0x0, /dev/ttyACM0 and /dev/video0 present.
- Verified stop cause candidate: Pi clock was about 8.4 s ahead of the laptop. Automatic heartbeats/start are rejected when |Pi time + offset - laptop sent_at| > 1 s ("Expired automatic control" -> Automatic cancelled). The connect-time offset was measured as the midpoint of a fresh SSH login + Python start, which is biased by connection setup and can approach the 1 s limit on its own. Fix: server sends clock_sync over the already-open agent pipe on ready and every 15 s; agent keeps the minimum-latency estimate (max of last 6 samples) as car.clock_offset. The 1 s freshness limit is unchanged.
- Laptop test run (run_tests.cmd -> results/tests_20261112.txt): 30 tests OK.
- DE10 restore 13:13-13:19 via COM5 (FTDI 0403:6001, 115200; scripts hps_probe.py / hps_net.py / hps_watch.py, logs results/hps_*.txt): HPS Ubuntu was booted (up 23 min), AES image already loaded this boot (device tree bridge@0xc0000000, fpga0 status operating, history shows boot_aes + service start), hps_service listening 127.0.0.1:8765. eth0 carrier up but no IPv4.
- Verified cause of the disappearing address: NetworkManager ran dhclient on eth0; with no DHCP server it re-activated and flushed the manual address after ~20 s. Fix (runtime only, lost on reboot, no config/boot files changed): `nmcli device set eth0 managed no` then `ip addr add 169.254.152.241/16 dev eth0`. Address then stable. After a reboot: run tools/boot_aes.py, start the service (results/start_service.log command), then these two commands.
- Laptop -> SSH -> HPS -> FPGA: all 12 cases PASS backend=fpga (results/fpga_verify.txt).
- Dashboard restarted 13:20 (clean app disconnect, then restart_dashboard.cmd -> launch.py): phase connected, Arduino guarded, PWM 0, camera ~12-14 FPS, lane_valid true at the stationary position. Clock sync over agent pipe: -8.842 s and -8.837 s (5 ms agreement). 10 auto_heartbeat commands accepted with no expiry error, no motion. Station ESP COM8 not present (unrelated to autonomy).
- First recorded run 13:23 (started by the user from the app at PWM 60): ran 23.2 s, 174 drive commands, NO heartbeat/clock/camera/Arduino stop. Stop cause: "Lane invalid: Two supported lane tracks required" then recovery timeout (results/pi_logs/run_20261112_132313_289_pause). Frames show a right-hand bend; the old law steered to the lane centre at a FAR row (ys[2]), which on a bend lies inside the curve -> 81-84 deg (right) while approaching the inner/right line -> corner cut; the outer line then left the detection band, motors stopped, and a stopped car cannot recover. Floor horizon moved ~45 px down over 3.5 s: camera tilting up while driving (check mount).
- Fix (autonomy.py): steering = 0.7 * near lateral position (each boundary's tangent from its nearest observed point extended to analysis row 200, max 72 rows) + 0.3 * far centre. Replay of the run: 97 -> 114 deg (left) as the right line approaches; old 84 -> 93. New bounded single-boundary mode: if only one boundary is visible, its side matches (<=90 px) a two-boundary frame no older than 1.5 s, steer away from it using that frame's lane width; otherwise/after 1.5 s the existing pause (motors stopped, 2 s reacquire, then cancel). Start still requires 3 two-boundary frames; stale camera, heartbeat, watchdog, Stop unchanged. Events record 'single' entry/exit.
- Tests: 35 OK on laptop (5 new DriftRecoveryTests with recorded frames in results/lane_run_20261112). Deployed via reconnect 13:29; clock offset -8.90 s; lane_valid, PWM 0. Physical result of the new steering: NOT yet tested.
- Second recorded run 13:32 (PWM 40, near-lateral law): 38.7 s / 290 commands, then single-left 1.4 s, pause, stop. Frames: car approached a right bend still angled left; near term (70% weight) held 92-99 deg and the car drove past the bend. Runs 1 and 2 had nearly identical pixel inputs but needed different steering: raw image positions mix heading and offset, so pixel-weight tuning was abandoned.
- Ground-plane calibration 13:42: user placed car centred and straight on a straight section with the camera mount fixed. New `snapshot` action (agent + server whitelist; saves the 40-frame ring buffer, never touches motors) -> results/pi_logs/logs/run_20261112_134217_805_snapshot. Fitted straight boundaries (max residual ~1 px): horizon yh=116.78, vanishing xv=169.74, width growth k=4.2117 px/row, camera lateral offset c0=0.0288 lane widths (320x240 analysis units). Stored as CAL in autonomy.py. Focal length f=100 analysis px is ASSUMED (only scales forward distance).
- New steering: boundary points -> floor coordinates in lane widths; centreline normalised by measured width; pure pursuit to the centreline at 0.8 lane widths ahead (target at most 0.3 beyond observed support); assumed rear offset/wheelbase 0.6; gain 3. Keep-off rule: if a boundary is within 0.25 lane widths at the nearest observed row, never steer toward it and add 90 deg/lane width away. Single-boundary mode uses constant lane width 1.0 and the same rules (1.5 s bound, side identity within 0.35 normalised). Replay: calibration 94; run 2 81 -> 70 (right into the bend; old 92-99); run 1 last frame 100 (away from the inner line; old law would have stopped). Offset test: lane centre -0.2 -> steers left, +0.2 -> steers right.
- Synthetic straight-lane tests redrawn from the calibrated camera model (old synthetic horizon at row 94 did not match the real camera). 38 tests OK on laptop. Deployed 13:47; live straight placement reads 94 deg, 11.3 FPS, PWM 0. If the camera is moved or re-angled, repeat the calibration snapshot.
- Runs 15:49-16:07 local Pi time (user): 25 s, 26 s, 6 s, 37 s. 15:57 run steered lock-to-lock (70 <-> 118) = over-aggressive pursuit gain 3 + margin 90, and accepted false boundary pairs of width 0.26-0.37.
- Replaced pursuit with a Stanley-style controller (autonomy.py): offset of lane centre at the nearest observed row + lane heading measured over the nearest 0.3 lane widths only; servo = 94 - (1.2*heading_deg + deg(atan(1.2*offset))); exponential smoothing (0.7 newest) in Autopilot; keep-off rule kept (margin 0.25, gain 40, never steer toward a near line). Gains chosen by a kinematic simulation sweep (0.5 and 1.0 lane widths/s, servo-to-wheel scale 0.7-1.4): worst overshoot 0.04 lane widths, settle <= 2.5 s; previous gains overshot 0.15. Width check: median >= 0.5 and all > 0.35 lane widths (rejects the false pairs).
- Replay: straight calibration 96; perfect synthetic straight 94 (heading -0.1); bend frames full right (car ~30 deg to lane at its nose); run-1 last frame 97 (away from inner line). 28/29 tests pass in the cloud copy; the 8 Nov 230-frame test was NOT rerun on the laptop (Explorer focus problem). Deployed 14:12 via reconnect. Not yet driven.


## Lane detector and steering rewrite - 14 November 2026 (car not connected; NOT yet driven)
- User report: car drifts to the right, is not centred, and the two boundaries are not detected correctly. Car was offline, so this was diagnosed from the 12 Nov recorded frames and a new closed-loop simulation (Project_Car_Dashboard/lane_sim.py, laptop only).
- Causes found in the 12 Nov code: (1) runs touching the image border were discarded, but the lane is wider than the image near the car, so the closest part of each marking (and the whole inner marking in a bend) was ignored; (2) steering used the lane heading measured 0.45-0.75 lane widths AHEAD with gain 1.2, so a bend seen ahead gave full lock (70) immediately and the car cut into the inner line (to the right on this clockwise track); (3) one-boundary driving was limited to 1.5 s, but in a bend the inner marking is out of view for the whole bend, so the car stopped there. In simulation the 12 Nov controller ends 0.6 lane widths right of centre in a right-hand bend and stops.
- New autonomy.py: boundaries are the INNER EDGES of the markings (valid even when the marking is cut by the image border); each row gives position as a fraction of the measured lane width (independent of camera pitch/height); steering is pure pursuit to the lane centre 0.7 lane widths ahead (STEER_GAIN 1.0, smoothing 0.6, step 8 deg per command, integral 4 deg/(lane width*s) capped at 6 deg, keep-off margin 0.2). One-boundary mode puts the centre half a lane width square to the line on the floor and continues while the line moves less than 0.2 lane widths between frames, up to SINGLE_LINE_S = 10 s since the last two-boundary frame (was 1.5 s). Start still needs three two-boundary frames; stale camera, heartbeat, Stop, watchdog and the 2 s recovery timeout are unchanged.
- CAL refitted on inner edges from the same 12 Nov calibration frame: yh 115.85, xv 171.02, k 3.669, c0 0.0248. f = 115 px is a rough estimate from marking-width foreshortening (about 105-130). If the camera is moved, repeat the calibration snapshot.
- Evidence: all 80 saved frames of the two failed 12 Nov runs now have two boundaries (steering ramps 90 -> 81-83 into the bend instead of 70); 232/232 frames of the 8 Nov sequence valid; calibration frame reads 94. Simulation: recentres from +/-0.25 to within 0.01; full laps both directions at bend radius 1.6 within 0.12 lane widths with no stops; still within 0.25 with focal length 95/140, 4 deg steering trim, tighter bend 1.4, longer wheelbase/weaker servo, and a pitched/yawed camera. 38 autonomy tests + 9 dashboard tests pass on the laptop.
- Limits: simulation uses assumed wheelbase/servo geometry and a clean floor; not a substitute for a track run. Objects on the mat can still be taken for a boundary (images/placement_before.jpg). Previous version: results/backups/autonomy.py.20261114 and test_autonomy.py.20261114. Deploy = app Reconnect (copies agent.py + autonomy.py).
- First track run: low PWM, watch the overlay (green = inner edges, blue dots = lane centre, magenta ring = pursuit target). If it weaves, lower STEER_GAIN; if it runs wide in bends, raise it or lower LOOKAHEAD.


## Sharp-bend stall and turn-in fix - 14 November 2026 (deployed 11:5x via Reconnect; NOT yet driven)
- First real runs with the rewritten detector (new venue, printed track with ~45-50 degree kinks): lane following worked on straights and gentle bends; five runs ended at sharp bends. User videos + Pi logs (results/pi_logs_20261114: drive_trace.jsonl, run_*_pause frames).
- Found: (1) STALL - in the last run the camera picture is identical for the final seconds while the car is commanded forward PWM 50 at steering 79: the car stops moving at high steering angle and sits until the 10 s one-boundary limit. PWM 50 is barely above the motors' dead band (about 5 cm/s on straights in the video). (2) Car size was assumed too small: overhead video shows the body about 1.15 lane widths long and 0.5 wide, so the rear cuts the inner corner and the front-right corner ended on the inner line. (3) Autonomy used servo 70-118 although the firmware allows 60-130.
- Changes (autonomy.py only): servo range 64-124; WHEELBASE 0.8, REAR_OFFSET 1.0, LOOKAHEAD 0.6, STEER_GAIN 1.2; with one boundary visible keep 0.46 (not 0.5) lane widths from it; motor PWM = selected PWM x (1 + 0.6 x steering fraction); stall assist: steering >= 12 deg off centre and measured offset/steer unchanged for 1.2 s -> +5 PWM per 1.2 s up to +45, removed when the picture changes; absolute cap PWM 150. Image-difference stall detection was tried and rejected (lighting flicker gives the same frame difference moving or stopped).
- Arduino firmware NOT changed: its differential already gives inner/outer wheel speed about 0.71 at full lock, which matches the car's geometry; the missing part was total power, which is now commanded from the Pi. Previous autonomy: results/backups/autonomy.py.20261114b.
- 50 tests pass (41 autonomy incl. 3 new TurnPowerTests, 9 dashboard). Simulation with the measured car size: laps at bend radius 1.6 within 0.15 lane widths. A bend tighter than the car's minimum radius (about 1.4 lane widths at 30 deg wheel angle) still fails in simulation: the car runs wide and loses the lane. The real kinks may be that tight; no reversing/multi-point turn is implemented.


## Stronger steering, back-up-and-retry, then body clearance - 14 November 2026
- 11:5x run still ran wide: steering was far too gentle (pure pursuit about the rear axle; 93 -> 78 in ten seconds with the line dead ahead). Replaced by "point the front wheels at the lane-centre target 0.6 lane widths ahead" (STEER_GAIN 0.9). Added back-up-and-retry: lane lost while driving, or a boundary within NOSE_AT_LINE of straight ahead -> stop, reverse 2 s at 1.3x PWM with the wheels turned the other way, stop, look again; at most 3 in 40 s; heartbeat/camera/Stop rules unchanged. Simulation speed corrected to the real car (about 0.15 lane widths/s at PWM 50).
- 12:15 run (user: "perfect"): nearly a full lap. Overhead video shows the front in the lane but the rear of the body riding the INNER line in every turn (long-car off-tracking). This working version is saved in Project_Car_Dashboard/results/backups/working_20261114_1215/; restore_working_version.cmd copies it back (then press Reconnect).
- Body clearance change (deployed after 12:15, NOT yet driven): in a bend the front is aimed toward the outside by SWING x CAR_REACH^2 x curvature / 2, capped at SWING_MAX 0.2 lane widths; bend judged from steering averaged over 1 s; the swing is excluded from the offset integral. SINGLE_HALF 0.42, NOSE_AT_LINE 0.08, SINGLE_LINE_S 60 s (a 180 degree bend takes about 30 s at this speed; frame-to-frame continuity is the real check). lane_sim.py now reports 'body' = farthest any body corner gets from the lane centre (0.5 = marking's inner edge).
- Simulation, bend radius 1.6: worst body corner 0.68-0.73 before, 0.52-0.56 after; front up to 0.28 outside. A 1.15 x 0.5 lane-width car cannot stay fully clear of both lines at that radius; this splits the error evenly. 58 tests pass (49 autonomy, 9 dashboard). Arduino firmware unchanged.


## Second FPGA (car board) - 14 November 2026
- The second board is a Terasic Cyclone V GX Starter Kit (JTAG ID 0x02B020DD, 5CGXFC5C6F27C7), NOT a DE10-Standard: no HPS, so no Linux/SD boot and the first board's HPS service cannot be reused. USB-Blaster (PID 6001) driver installed on this laptop (user approved the UAC prompt).
- New project C5G/aes_gcm_c5g: same AES-GCM core and aes_hps_regs register bank, wrapper rtl/aes_c5g_top.vhd with internal oscillator /2 clock and JTAG In-System Sources and Probes access; NO board pins used (pin table could not be confirmed). Compiled, programmed by .sof (volatile), 12/12 custom integration cases pass over JTAG (tools/check_board.py), repeated six times. First bridge version failed 1/12 (source bits crossing clock domains one at a time); fixed with an 8-clock settle.
- Results and click-by-click steps with GUI screenshots: C5G/aes_gcm_c5g/GUIDE.md. 2,706 ALMs, 3,416 ALUTs, 4,022 registers, 4 RAM blocks; Fmax 82.13 MHz (slow 85 C) at a 50 MHz constraint, all slacks positive; power estimate 262.18 mW, low confidence.
- Not done: any link from the car's Pi to this board (needs UART + confirmed pins), flash image for power-up, measured power.


# Crypto roles swapped - 23 November 2026
- Car now encrypts/decrypts in Python on the Pi (agent.software_crypto=true; AES_GCM_Redesign/python_model is copied to the Pi on Connect). Station (laptop, COM8 ESP) now uses the DE10 FPGA (station.software_crypto=false, station.hps_port=18765, fpga.used_by="station"). Previously the Pi reached the DE10 through a reverse tunnel and the station used software.
- fpga_link.py start_station(): laptop-only tunnel 127.0.0.1:18765 -> DE10 127.0.0.1:8765, checked with a known hardware case; no Pi reverse tunnel. If the DE10 check fails, both sides switch to the existing plaintext mode (they must use the same mode). UI shows "Car: PYTHON AES-GCM | ..." and the station's "DE10 FPGA AES-GCM | COM8".
- Verified on hardware (DE10 restored with restore_de10.py): 12/12 FPGA cases through the new laptop tunnel; Python model matches all 12 FPGA results; 3 rounds of car(Python)->station(FPGA) and station(FPGA)->car(Python) frames opened; a tampered frame was rejected by the FPGA. 22 dashboard/plaintext/traffic tests and V2X tests pass.
- NOT verified live: Pi was unreachable (uav.local not resolving), so the new car agent was not deployed and no real ESP-NOW traffic was exchanged. Restart the dashboard server (server.py changed), then Connect. Old files: Project_Car_Dashboard/results/backups/before_crypto_swap_20261123/.
- LIVE (23 Nov 11:50): Pi reachable again; dashboard restarted and connected in secure mode. Car radio "PYTHON AES-GCM | /dev/ttyUSB0", station "DE10 FPGA AES-GCM | COM8". Over 16 s the station received and FPGA-verified each new car message (rx 6276->6283) and sent its own (tx 3580->3587); the car verified the station's messages and got authenticated receipts. Snapshot: Project_Car_Dashboard/results/crypto_swap_live_20261123.json. Motors stayed stopped.


# Message panel redesign - 23 November 2026
03 / COMMUNICATIONS now shows two lanes, "Car → Station" and "Station → Car". Each lane names who encrypted (car: Pi Python AES-GCM; station: laptop DE10 FPGA, read from the live radio/station status), a three-step check (encrypted, sent by radio, verified by the receiver), the readable message fields, and the hex behind "Show bytes". Car → Station counts as verified when the station reports that sequence (or later) as Verified, or the car got an authenticated receipt. Packet history shows "Car → Station"/"Station → Car" and marks receipts. Buttons: "Send from car" and "Send from station". Old web files: Project_Car_Dashboard/results/backups/before_inspector_20261123/. Checked live in the browser, no console errors.


# Live message view - 23 November 2026
03 / COMMUNICATIONS replaced again (user request): a live status bar (Car box, middle "right now" box with a dot moving along the arrow, Station box) animates every real message in order: sender "Encrypting with <its crypto>" -> "Sending"/"Receiving" -> receiver "Verifying with <its crypto>" -> "Verified ✓"/"Rejected ✕". The step timing is an animation of each real message, not hardware timing. Below it, a chat-style "Conversation" list (car left, station right) shows every message and receipt in order with readable plaintext, who encrypted it and who verified it; click a message for its bytes. server.py now keeps station.log (per-message station results) so Car → Station messages show the station's actual verify result. Both sides send independently every 3 s and answer each message with a receipt. Backups: results/backups/before_timeline_20261123/.


# Car | Station split view and sequence numbers - 23 November 2026
- The chat-style conversation list is replaced by a split view under the live status bar: Car (left) and Station (right), each with 1 received ciphertext, 2 decrypted message, 3 tag + Valid/Invalid, 4 outgoing plaintext. Station data is the station's OWN record (server.py station.log now keeps plaintext/ciphertext/tag/decoded per message), not copied from the car. Live check: car sent #7050 -> station received/verified #7050; station sent #4348 -> car received/verified #4348. Backups: results/backups/before_split_20261123/.
- Why the numbers differ (e.g. car #7050, station #4348): each sender has its own durable counter in its state database (V2X_Communication/v2x/state.py reserve()), +1 for every message it sends, including receipts, never reset under the same key, because the sequence is part of the AES-GCM nonce (protocol.iv_for = sender id + sequence). The car's counter has been in use since 7 Nov with more sending (including runs without a station); the station's sqlite was the one that sent less. They cannot be "synchronised" by resetting a counter (that would reuse nonces under the same key). The only safe way to restart both at 1 is a NEW pair key + NEW state files on both sides (python -m v2x.provision, README step 1). Not done.


# Transmit / Receive per side - 23 November 2026
Split view now: each side (Car | Station) has TRANSMIT (plaintext to send words+hex, ciphertext, authentication tag generated) and RECEIVE (received ciphertext, received tag, tag comparison Match/Mismatch, decrypted plaintext). Plaintext preview box, AAD details and footer are hidden (elements kept for script references). Live check: station Tx ciphertext f53c64a6... equals car Rx ciphertext; both comparisons Match. During this the laptop->DE10 SSH tunnel process exited once ("FPGA link lost") while the DE10 service stayed up; Reconnect restored secure mode. No automatic tunnel re-establishment exists yet. Backup of the previous web files: results/backups/before_txrx_20261123/ (the before_split_20261123 web copies were accidentally overwritten with the split version; before_timeline_20261123 still has the older layout).


# Send section removed, panel polish, packet-data survey - 23 November 2026
- "Send a message" compose block hidden (periodic messages continue). Car | Station panels restyled only (cards, coloured headers, Transmit/Receive icons, highlighted tag boxes); order and function unchanged. Backup: Project_Car_Dashboard/results/backups/before_polish_20261123/.
- Survey: Pi 5 has NO I2C devices (bus 1 empty), no GPS/IMU; USB has Arduino Uno, CP210x ESP32, HBVCAM camera. Arduino: 5 ultrasonic channels (RANGE), steering servo, 2 motors, lights relay pin, MQ2 smoke pin defined (D15/A1) with smoke_flag but not confirmed wired. Payload is fixed at 32 bytes (also the DE10 adapter's fixed packet profile) and currently full: lat/lon 8, speed 2, heading 2, accel 2, obstacle 2, hazard/role/flags 3, reference sender/sequence 12 (only used by receipts). More data needs a new message kind reusing those bytes, or extra frames.


# Car STATUS message (kind 4) - 23 November 2026 (NOT yet verified live: Pi went offline)
- V2X_Communication/v2x/protocol.py: new kind STATUS=4 with its own 32-byte layout (STATUS_PAYLOAD '!5HBBBBBhhBhBBBB6x'): 5 ultrasonic ranges (CH1 left-front, CH2 left-rear, CH3 right-front, CH4 right-rear, CH5 rear; 65535 n/a), steering_deg, pwm, direction (stopped/forward/reverse), drive_mode (manual, following lane, following one boundary, paused, backing up, automatic stopped), lane_valid, lane_offset_milli (lane widths x1000), lane_heading_ddeg, sign (none/stop/red/yellow/green/speed 40/60/100/120), pi_temp_dc, throttled flags, camera_fps, role, flags, 6 zero bytes. Plaintext mode kind 132. Payload size unchanged, so the DE10 FPGA and ESP firmware need no change.
- agent.py: car_status() builds it from live Arduino ranges (fresh <1.5 s), servo/PWM/direction, autopilot state, camera FPS, sign detector labels (fresh <2 s), Pi temperature and get_throttled. The car's periodic 3 s message is now STATUS instead of an empty awareness; the station still sends awareness; receipts unchanged.
- UI: car status shows as a labelled list (n/a greyed) in the Car/Station panels; KINDS adds "Car status".
- Tests: 22 dashboard + V2X tests pass; encode/decode and plaintext round trips checked. Deploy happens on Connect (copies agent.py and v2x). At 12:4x the Pi stopped answering (uav.local unresolved, 172.22.77.21 timed out); auto-reconnect is retrying. Backups: Project_Car_Dashboard/results/backups/before_status_20261123/.
- LIVE (23 Nov, after the Pi came back): deployed via auto-reconnect, secure mode. Car STATUS #7445 encrypted on the Pi and verified on the DE10 station. Values: left-front 142 cm, right-front 54 cm, right-rear 117 cm, left-rear and rear no echo; steering 94, PWM 0 stopped, manual; lane found, offset -0.063 lane widths, angle -34.8 deg; no sign; Pi 43.6 C, power OK; camera 8 FPS.


# Car STATUS layout v2 - 23 November 2026 (live)
User changes: no Pi temperature; one closest-obstacle reading instead of five; sign/light as an index; camera on/off. STATUS_PAYLOAD '!HBBBBBBhhBBBBB15x' = closest_cm (65535 none), closest_sensor (0 none, 1 left-front, 2 left-rear, 3 right-front, 4 right-rear, 5 rear), steering_deg, pwm, direction (0 stopped/1 forward/2 reverse), drive_mode, lane_valid, lane_offset_milli, lane_heading_ddeg, sign (0 none, 1 red, 2 yellow, 3 green, 4 stop, 5-8 speed 40/60/100/120), throttled, camera_on (0/1), role, flags, 15 zero bytes. Closest = smallest fresh (<1.5 s) ultrasonic reading. Live: STATUS #7763 verified by the DE10 station: closest 49 cm right-front, steering 94, stopped, manual, lane found offset -0.064, angle -37.8 deg, sign 0, power OK, camera 1. Backups: Project_Car_Dashboard/results/backups/before_status_v2_20261123/. The report page 9.3 "What will be added" still describes the older field list.


# Station STATUS message (kind 5) - 23 November 2026 (live)
- protocol.py: STATION=5, STATION_PAYLOAD '!iiBHBBBBHBB13x': latitude_e7, longitude_e7, location_source (0 n/a, 1 laptop location service, 2 fixed), location_accuracy_m, road_warning (0 none, 1 road works, 2 accident, 3 obstacle, 4 slippery), zone_speed_pwm (0 none), traffic_light (0 none, 1 red, 2 yellow, 3 green), fpga_ok, verified_count, role, flags, 13 zero bytes. Plaintext kind 133.
- Station location fixed in config.json station.location: 30.0963134, 31.3735754 ±50 m = AAST Cairo campus building, Sheraton (OpenStreetMap way 378111776; the Engineering building is not listed separately). Windows location service is denied for desktop apps on this laptop, so source 1 is not implemented.
- Station sends STATION every 3 s instead of the empty awareness. Dashboard Station header has Road warning / Zone speed limit / Traffic light selects (server action station_settings -> station agent). The car only displays these; nothing controls the motors.
- Live: car verified STATION #5575 (location, DE10 OK, 24 verified); setting road works + red reached the car and was verified; settings reset to none. 22 dashboard + V2X tests pass. Backups: Project_Car_Dashboard/results/backups/before_station_status_20261123/.


# Car obeys verified station messages - 23 November 2026 (checked stationary, NOT driven)
traffic.py TrafficPolicy.observe_station()/station_rules(): only tag-verified STATION (kind 5) messages, only in Automatic, ignored when older than 10 s (then the car's own camera rules apply). Station red OR yellow (user request) stops and latches until station green; road warning accident/obstacle stops; road works/slippery halves target PWM; zone speed limit caps PWM. The station can only lower speed or stop, never raise it. Camera yellow still slows to 65% (original car control code also only slowed on yellow: detector.py returned "f 50"). agent.py passes verified STATION payloads to autopilot.traffic. Live (stopped car): station yellow -> car traffic hold "Station: yellow light, waiting for green"; green -> hold cleared; settings reset to none. 26 traffic/dashboard/plaintext tests pass (4 new StationRuleTests). Backups: Project_Car_Dashboard/results/backups/before_station_rules_20261123/.
- Camera yellow now also stops (user: tested on the track that it should stop): traffic.py yellow latches a hold "Yellow light: waiting for green" until a confirmed green, like red; the 65% slow-down was removed. test_traffic updated (yellow hold, latch, green release). Deployed; Pi traffic.py SHA256 matches local. Backup: results/backups/before_yellow_stop_20261123/.


# Phone signs, long-range reading, new sign rules - 23 November 2026 (deployed, NOT driven)
- Phone images: Project_Car_Dashboard/phone_signs/*.png (19: stop, red/yellow/green light, bump, parking, speed 10-130), drawn by phone_signs.py in the style of the trained props (thin red ring, Arial Bold numbers; light = dark box with three lamps).
- Detection: sign_detector.py now = YOLO whole frame + YOLO traffic model on a zoomed centre view + phone_sign_reader.py (OpenCV: red ring + digit templates sign_models/speed_templates.npz, blue square with P, dark box with one lit lamp). phone_signs_check.py results (phone_signs/range.json): 0 false detections on 179 sign-free frames; smallest reliable size in the 480x360 frame: STOP/yellow/green/bump/parking 26 px, red 38, speed 10-90 38, 110-130 45, 100 60 (before: speeds 75-240 px, parking never).
- Rules (traffic.py): all speed signs set PWM = number, minimum 40 (10/20/30 crawl at 40); bump caps PWM 50 for 3 s after last seen; parking ends Automatic ("Stopped: parked at parking sign"), a new start clears it. Car status sign codes extended: 9-17 other speeds, 18 bump, 19 parking. 29 traffic/dashboard tests pass.
- Pi timing under live load: detection 433 ms/frame vs 265 ms before (zoom adds one traffic-model pass). Sign reaction (2 confirmations) ~1 s. Distances depend on the screen size: a ~6 cm phone sign is only ~30 px at roughly 0.3-0.4 m (focal length estimated); a larger screen/print gives proportionally more distance. Not tested with a real phone or while driving.


# Connection robustness + parking pull-over - 23 November 2026 (car offline: NOT deployed to the Pi yet)
- Why the app kept ending "not connected": manual Connect had no auto-retry; uav.local often fails to resolve with no fallback; a dropped DE10 tunnel stayed unencrypted until Reconnect; any page script error was shown as "Dashboard server unavailable"; a server restart left the page with an old token.
- Fixes: server.py live mode always retries every 10 s until Disconnect; falls back to the last working Pi address (private/last_pi_address.txt, saved after each successful login) when the name does not resolve; clear message "Car (Raspberry Pi) not found on the network..."; restore_secure() retries the DE10 every 30 s and switches both radios back to encrypted. web/app.js: display errors are caught per panel (small corner note) and never shown as a server failure; token refreshed after a restart/403. New supervise_dashboard.py (started by launch.py, single instance via 127.0.0.1:8098) restarts the server within ~6-15 s if it stops. Checked: killed the server twice, watchdog restarted it, open page recovered without reload, one watchdog after launching twice.
- Parking: a confirmed parking sign no longer just stops: Autopilot pulls over to the right (aim point shifted PARK_SHIFT 0.22 lane widths, PWM <= 45, no reversing), stops and ends Automatic when within 0.06 of that position and within 6 deg for 0.6 s, or after 8 s / lane lost. Car status drive_mode 6 = parking. Not simulated or driven.
- Tests: 79 pass (traffic incl. 2 new parking tests, dashboard, plaintext, autonomy). Pi not reachable at the time (uav.local unresolved, 172.22.77.21 silent), so the new car code deploys on the next connection.
- Phone sign images: Project_Car_Dashboard/phone_signs/ (19 PNG).
- User asked to remove the retry wording: message is now "Car (Raspberry Pi) not found on the network. Check the car is switched on and joined the hotspot." Automatic retries still run every 10 s but quietly (phase stays 'error', no "Connecting..." flashes, message kept) until the car answers.
- Cmd windows popping up (fixed): the watchdog had started server.py with pythonw.exe, so each ssh retry opened its own console window. supervise_dashboard.py now starts the server with python.exe + CREATE_NO_WINDOW, and server.py forces CREATE_NO_WINDOW on every child process. Checked: no visible console windows over 50 s of retries.

## 2026-11-23 Sign held in front of camera no longer disturbs lane tracking
- `autonomy.py`: `detect_lane(frame, ignore)` ignores lane pixels inside detected sign boxes, padded and extended 2.2x the box height downwards to cover the hand holding the phone (`sign_mask`). `Autopilot.hold_through_sign` reuses the last good lane for up to `HOLD_S=0.6` s when a sign is in view and the lane is lost or jumps by `HOLD_JUMP=0.25` lane widths or more.
- `sign_detector.SignWorker.recent_boxes()` returns boxes seen in the last 1 s; `agent.py` passes them to `detect_lane` and marks the sample `occluded`.
- Test (24 recorded lane frames with a phone sign and hand pasted in): mean steering error 8.0 deg -> 0.6 deg. 70 unit tests pass.
- Backups: `Project_Car_Dashboard/results/backups/before_sign_mask_20261123/`.

## 2026-11-23 Signs: only the project's own phone images
- The YOLO traffic model labelled most phone speed signs `parking_area` (386 of 540 test images), and the speed model mixed up numbers (20 as 120, STOP as 100...).
- `sign_detector.PHONE_ONLY=True`: the car now recognises only the 19 images in `phone_signs/`, via `phone_sign_reader.read` (YOLO and the STOP prop matcher are not loaded). Set it to False to bring the old models back (`YOLO_SKIP` still drops YOLO parking).
- `phone_sign_reader.py` now also reads STOP (red octagon, white letters in a middle band, not inside a dark box) and BUMP (red triangle, apex up, dark hump in the lower half).
- Tests: 0 wrong labels across all 19 signs at widths 26-200 px; 0 false detections on 179 sign-free frames; range 26-60 px wide depending on the sign; 3 ms per frame on the laptop (was ~430 ms on the Pi with YOLO).

## 2026-11-23 Trained phone-sign model + reader (combined)
- `sign_training/`: `make_dataset.py` / `make_parallel.py` paste the 19 `phone_signs/*.png` screens onto real track frames (tilt, glare, blur, hands); `train.py` trains YOLO11n at 320 px (12 + 15 epochs, Grad2/train_env); `evaluate.py` tests the car detector.
- Model: `sign_models/phone_signs/phone_signs.xml/.bin` (19 classes). `sign_detector.MODE='phone_model'` (falls back to 'phone_reader' if the model is missing; 'yolo' = old models).
- `SignDetector.detect_combined`: model finds signs; for speed signs and lights, `phone_sign_reader` reads the number / lit lamp inside the model box; the reader also scans the whole frame for missed speed signs and lights.
- Test (1,539 placed signs, 9 sizes): 0 wrong labels, 0 false detections on 179 sign-free frames; all signs found at 45 px wide and larger (most at 38 px, STOP/bump/parking at 26 px); 33 ms/frame on the laptop. Not yet on the Pi or tested with the real phone.

## 2026-11-24 Smooth parking pull-over
- `autonomy.py`: parking sign now runs 3 stages: pass (`PARK_PASS_S=1.0` s of normal lane following), glide (aim point moves right by `PARK_SHIFT=.22` along a smoothstep over `PARK_RAMP_S=5.0` s = S-curve), straighten (stop once within `PARK_DONE=.05` of the parking line and within 6 deg of the lane direction for `PARK_SETTLE_S=.4` s).
- The stage clock (`park_clock`) only runs while both lines are seen, so a sign seen in a bend waits and pulls over on the next straight; one-line (bend) frames keep normal single-boundary steering.
- Lane hidden briefly while parking: keeps last steering at `PARK_PWM` for up to `PARK_HOLD_S=.8` s, then stops where it is.
- The drift correction (integral) now aims at the parking line, not the lane centre.
- Limits: `PARK_MAX_S=15` s of actual parking, `PARK_WAIT_S=45` s overall.
- Simulator (lane_sim, real speed ~0.15 lane widths/s): straight -> "Parked beside the right line" in 9.1 s, straight, right edge 0.38 (line at 0.50). Sign in a bend -> follows bend, parks after it, ended by the 15 s limit at 0.25 (right edge near the line). 72 unit tests pass. Not tested on the real car.
- Backup: `Project_Car_Dashboard/results/backups/before_parking_20261124/`.

## 2026-11-25 Grad2 folders reorganised (safe tidy-up)
- Live folders unchanged: Project_Car_Dashboard, V2X_Communication, AES_GCM_Redesign, DE10.
- Moved: book, HW project updates -> `2 Reports\`; pp -> `3 Presentations\`; AES128, AES GCM, C5G, Project Codes -> `4 FPGA development\`; car control -> `5 Original car code\`; old Final Report 2 versions and old notes -> `Archive\`.
- Map: `README.md`. Every move: `Archive\moves_20261125.csv`; undo: `Archive\UNDO_moves_20261125.ps1`.
- DE10/presentation builders now point to `3 Presentations\pp`. Dashboard restarted and imports checked after the move.

## 2026-11-25 Clean-up of old and generated files
- Recycled (Recycle Bin, list in `Archive\recycled_20261125.txt`): Python caches, ModelSim temp/transcript/work libraries, Quartus db/incremental_db (regenerated on compile; output_files kept), literature-deck `.build` intermediates, Arduino/ESP build outputs, duplicate v4 DRAFT report, sign_training/stage1.pt, 3 large .wlf waveforms, results/pi_logs (12 Nov) and results/backups except what the tests use (2 recorded runs in results/pi_logs/logs, results/backups/autonomy.py.20261114), DE10/presentation (except the Part 4 deck), 10 DE10 network debug scripts in Project_Car_Dashboard (hps_net/probe/watch, diag_fpga, fpga_verify, restart_dashboard, restore_working_version).
- Moved: DE10/de10_test, DE10/bridge_test -> `4 FPGA development\DE10 early tests`; results/presentation_media -> Archive; AES GCM zips -> Archive; comm esp folders -> `Archive\ESP comm tests`; DE10_Part4_Line_Explanations.pptx -> `3 Presentations\pp`.
- Kept: train_env, sign_training/dataset and runs. Grad2 without train_env: about 1.65 GB.

## 2026-11-30 Working-project-only clean-up and app icon
- AES_GCM_Redesign keeps rtl, quartus (bdf/bsf/project), python_model; tests, sim, tools, results, screenshots, docs, standalone output_files -> `Archive\AES_GCM_Redesign tests and evidence`.
- DE10 keeps aes_gcm_hps (project, rtl, output_files, deployment rbf, software, tools\transfer_rbf.py, hps_isw_handoff) and bridge_test (soc_system); linux image, SD backup, reference CD, logs, sim, results, images, build logs -> `Archive\DE10 setup, recovery and evidence`.
- Project progress updates keeps the PDFs; build scripts, backups, qa, assets -> `Archive\Progress report build files`. Presentations and Thesis unchanged (user keeps all).
- New app icon `Project_Car_Dashboard\web\app-icon.ico`, set on `Autonomous Project Car.lnk`.
- Checked: DE10 qsf paths, dashboard deploy paths, imports, 88 dashboard tests, V2X tests, Python model validation. Not checked live (car away).

## 2026-11-30 Generated and unused files moved (folders renamed by user: AES_GCM, zArchive)
- All paths updated for AES_GCM_Redesign -> AES_GCM and Archive -> zArchive (server.py, hps_service.py, aes_hps.qsf, Nist Tests scripts, READMEs).
- To `zArchive\Generated and unused (30 Nov)`: Quartus .qws/pin dumps, DE10 compile reports (aes_hps.sof kept), hps_isw_handoff, DE10 check/transfer helpers, bridge_test except soc_system + soc_system.qsys/.sopcinfo, old dashboard output logs, phone_signs_check.py, evaluation.json, .gitignore files, old aes_gcm_interactive copy in Nist sources. Exported VHDL (rtl/generated, quartus/*.vhd) to `zArchive\AES_GCM_Redesign tests and evidence\exported vhdl`.
- Checked: DE10 qsf + soc_system files present, all dashboard/V2X tests pass, NIST model validation passes.
