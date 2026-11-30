# V2X communication — car and station

Message format, encryption endpoint and ESP32 radio link used by the Orange Truck car and the station. Field-level details are in [PROTOCOL.md](PROTOCOL.md).

The dashboard (`..\Project_Car_Dashboard`) runs both sides: `agent.py` imports the `v2x` package on the car (Raspberry Pi, Python AES-GCM) and on the station (laptop, DE10 FPGA through the HPS service).

## Files

| File | Purpose |
|---|---|
| `v2x/protocol.py` | 80-byte frame (32-byte header + 32-byte ciphertext + 16-byte tag), message types 1–5, car STATUS and STATION payloads |
| `v2x/endpoint.py` | Seal (encrypt + tag) and open (verify before use) |
| `v2x/state.py` | Durable sequence counter (never reset under a key) and replay protection |
| `v2x/rpc.py` | Client to the DE10 HPS AES-GCM service |
| `v2x/hps_service.py` | AES-GCM service that runs on the DE10 HPS (FPGA or Python model backend) |
| `v2x/plaintext.py` | Unencrypted fallback mode used when the DE10 is unavailable |
| `v2x/radio.py` | USB serial framing to the ESP32 |
| `v2x/provision.py` | Creates a NEW key pair and new endpoint state |
| `firmware/V2X_Bridge/V2X_Bridge.ino` | ESP-NOW bridge firmware, the same on both ESP32 boards |
| `tests/test_stack.py` | Protocol, tamper, replay, persistence and RPC tests |

## Tests

```powershell
python -m unittest discover -s tests -v
```

## Keys

For a new pair only: `python -m v2x.provision private`. Never reuse an old key with new state, and never reset the sequence counters under the same key.

The standalone two-device test program (`app.py`) is archived in `..\Archive\ESP comm tests\V2X two-device app`.
