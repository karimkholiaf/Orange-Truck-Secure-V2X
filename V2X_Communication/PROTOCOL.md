# Project V2X message and transport specification — version 1

## Purpose and standards relationship

This is a compact **V2X-inspired demonstration**, not an interoperable CAM/DENM stack. ETSI CAM carries awareness information such as station identity, position, speed, heading and acceleration. DENM describes events with timing, location and event categories. We adopt those concepts; our binary encoding, identity model, units, clock epoch, message IDs and hazard codes are project-specific. We do not implement ASN.1 UPER, ITS-G5/C-V2X, certificates or ETSI message signing.

References checked 2026-11-07:

- [ETSI EN 302 637-2 V1.4.1 — CAM](https://www.etsi.org/deliver/etsi_en/302600_302699/30263702/01.04.01_60/en_30263702v010401p.pdf): awareness field selection.
- [ETSI EN 302 637-3 V1.2.2 — DENM](https://www.etsi.org/deliver/etsi_EN/302600_302699/30263703/01.02.02_60/en_30263703v010202p.pdf): event notification concepts. These are identified reference editions, not a claim to implement the latest ITS specification.
- [NIST SP 800-38D](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-38d.pdf): AES-GCM authenticated encryption and IV uniqueness.
- [Espressif ESP-NOW guide](https://docs.espressif.com/projects/esp-idf/en/latest/esp32/api-reference/network/esp_now.html): v1 payload limit 250 bytes; submission/MAC success is not application delivery; callbacks should queue work.

## What the two endpoints send

Car: awareness (type 1) about once per second initially; a hazard (type 2) when a real detector or explicit synthetic test supplies an event. Station: awareness/status or a hazard warning. Both return authenticated receipt (type 3) for accepted awareness/hazard packets; receipts do not trigger receipts. The receipt refers to the original sender and sequence. The app reports receipt timeouts, with no automatic retransmission in v1; the next periodic state update is newer and more useful. A receipt means authenticated application reception, never that a motor action occurred.

No network motor-control commands are implemented. The car controller remains separate. PWM=50 is not 50 cm/s; until measured speed is available, send speed unavailable. Missing GNSS/heading/acceleration/range remain unavailable. Synthetic fixtures set bit 7 and are labeled test data.

## Wireless packet: exactly 80 bytes, network byte order

| Byte offset | Size | Field | Protection |
|---|---:|---|---|
| 0 | 4 | ASCII `V2X1` | AAD |
| 4 | 1 | Version = 1 | AAD |
| 5 | 1 | Type: 1 awareness, 2 hazard, 3 receipt | AAD |
| 6 | 2 | Key ID (selector, not secret key) | AAD |
| 8 | 4 | Sender node ID; car=1, station=2 initially | AAD |
| 12 | 4 | Intended receiver node ID | AAD |
| 16 | 8 | Persistent sender sequence, starting at 1 | AAD |
| 24 | 8 | Unix UTC timestamp in milliseconds | AAD |
| 32 | 32 | AES-GCM ciphertext | Encrypted and authenticated |
| 64 | 16 | Full 128-bit GCM tag | Authenticates AAD and ciphertext |

No padding or fragmentation on air. No key on air. IV is reconstructed as `sender_id (4 bytes) || sequence (8 bytes)`, exactly 96 bits. Header is two 128-bit AAD blocks; plaintext is two 128-bit payload blocks. This fits the existing FPGA core directly. AAD's length block contains 256 AAD bits and 256 ciphertext bits. The packet uses 80/250 ESP-NOW v1 payload bytes.

## Decrypted payload: exactly 32 bytes

| Offset within payload | Size | Field | Unit / allowed values |
|---|---:|---|---|
| 0 | 4 signed | Latitude | degrees × 10^7; unavailable = -2147483648 |
| 4 | 4 signed | Longitude | degrees × 10^7; same unavailable |
| 8 | 2 | Speed | cm/s; unavailable = 65535 |
| 10 | 2 | Heading | degrees × 100, 0–35999; unavailable = 65535 |
| 12 | 2 signed | Longitudinal acceleration | cm/s²; unavailable = -32768 |
| 14 | 2 | Obstacle range | cm; unavailable = 65535 |
| 16 | 2 | Hazard | 0 none, 1 obstacle, 2 hard braking, 3 station warning |
| 18 | 1 | Role | 1 car, 2 station |
| 19 | 1 | Flags | See below |
| 20 | 4 | Referenced sender | Nonzero only for receipts |
| 24 | 8 | Referenced sequence | Nonzero only for receipts |

Flags: bit 0 valid position (both coordinates), 1 speed, 2 heading, 3 acceleration, 4 range, 5 brake state known, 6 brake active, 7 synthetic test data. Invalid/unavailable fields must contain their sentinel. Brake-active requires brake-known. Unspecified sensor values never become zero measurements by default. Application values are fixed-point integers; no host float or native-endian structures go on the wire.

## Key, nonce and replay lifecycle

Provision a fresh random AES-128 pair key locally; copy it securely to car Pi and station HPS. Node IDs must be unique under that key. Key ID is authenticated but does not itself make an IV unique. A SQLite transaction durably reserves the next sequence **before** encryption. Allocation scope is the actual key's fingerprint plus sender ID, so renaming a key ID does not reset its counter. Failed encryption consumes the reserved sequence. v1 stops at 2^63−1; never wrap.

Receiver checks exact format and allowed peer/key ID, verifies GCM, validates payload and freshness, then atomically persists the highest accepted sequence before returning plaintext to the application. Reject duplicates and out-of-order data; this favors current telemetry and is not a reorder window. Reject packets older than 5 seconds or more than 1 second in the future. Both endpoint clocks must be synchronized for live use. A forged high sequence never changes receiver state because authentication happens first.

Keep each endpoint database through reboot. If state is lost, corrupted, restored from an old backup or cloned, stop using that key and provision a fresh pair key at both ends. Software cannot detect every disk rollback; the operator must not reuse a key with reset state. Do not run the same sender identity from separate copied databases. One database can safely allocate from multiple local processes, but a serial port should have only one owning app.

Pairwise symmetric authentication proves possession of the pair key; it is not public-key vehicle identity or non-repudiation. Broadcasting encrypted bytes does not give every nearby station the ability to decrypt them. This first deployment accepts one configured peer; multiple stations need separate provisioning/identity design.

## Pi to HPS contract (step 3)

Selected transport: TCP over an authenticated SSH tunnel, not plaintext TCP exposed to the network. Service binds only 127.0.0.1:8765 on HPS. Pi forwards its own local port to that service. The station app connects directly to its local HPS service and ESP USB, requiring no Pi or Arduino.

One request/response per TCP connection: 4-byte unsigned big-endian length, then ASCII JSON, maximum 2048 bytes. Timeout 5 seconds. Request has exactly `version`, `op`, `key`, `iv`, `aad`, `data`, `tag`; byte strings are hex. `op` is encrypt/decrypt. Key=16 bytes, IV=12, AAD=32, data=32, tag empty for encryption or 16 bytes for decryption. Key travels only inside the local authenticated link, never ESP-NOW.

Response: `version:1`, `status:"ok"`, `backend:"fpga"` or `"model"`, `auth_ok` boolean, `data` hex, `tag` hex. Errors return `status:"error"` without secrets. Failed authentication returns no plaintext. Client rejects model responses unless `--allow-model` is explicit. There is no automatic software fallback.

The HPS-to-FPGA adapter is still pending. `--fpga-command` invokes a future executable using this same JSON contract on stdin/stdout, with a 5-second timeout. It must serialize device access, configure key/IV/AAD/text lengths, stream AAD then data using ready/valid, wait for completion, verify auth_ok before output, and reset/abort on timeout. The old LED bridge register map is not an AES register map and is not used here. The command boundary allows a later C driver without rewriting Pi packaging.

## Host to ESP32 and radio contract (step 4)

USB serial 115200, newline-terminated ASCII: `TX <160 hex characters>`. ESP decodes that to exactly 80 radio bytes and broadcasts on channel 1. Receiver queues 80-byte packets and emits `RX <12 hex MAC characters> <160 hex characters>`. `PING` obtains `READY V2X1 ...`; `QUEUED` only means ESP-NOW accepted submission. `ERR ...` and `DROP n` expose errors/queue overflow. Source MAC is diagnostic; authenticated node ID establishes the logical peer.

Firmware performs no AES and stores no pair key. Broadcast ESP-NOW link encryption is off; FPGA-produced application AES-GCM protects payloads. Queue depth 16, bounded serial lines and bounded callback work. No manual MAC edits required for two boards. Both endpoints use identical firmware. Existing chat firmware is preserved separately and is incompatible with this new binary protocol; it must be replaced only when deploying/testing hardware.

## Current evidence and pending hardware

See `results/python_tests.log`, `results/demo.json`, `results/vhdl_validation.json`, and `results/firmware_compile.log`. Local RPC tests and simulated serial framing are not radio tests. ModelSim confirms actual BDF VHDL encrypt/decrypt/reject behavior for these exact 32-byte message payloads and 32-byte AAD. Physical FPGA adapter, HPS Python version/network configuration, firmware uploads and wireless tests remain pending. Autonomous driving remains pending independently.
