"""Create local-ESP bench configuration; software crypto must be explicitly selected."""
import argparse
import json
from pathlib import Path

R=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('--port',required=True,help='Actual ESP32 serial port, e.g. COM7 or /dev/ttyUSB0')
p.add_argument('--node',type=int,choices=(1,2),required=True)
p.add_argument('--private',type=Path,required=True,help='Provisioned key/state directory')
p.add_argument('--software-model',action='store_true',help='Permit explicitly started local HPS software model')
a=p.parse_args()
private=a.private.resolve();key=private/'pair.key';state=private/('car.sqlite' if a.node==1 else 'station.sqlite')
if not key.is_file() or not state.is_file():p.error('Provision a NEW pair and copy its correct endpoint state/key first')
config=dict(connection='local',agent=dict(role='car' if a.node==1 else 'station',vehicle_enabled=False,
            camera=False,radio_enabled=True,esp_port=a.port,node=a.node,peer=3-a.node,key_id=1,
            key_file=str(key),state_file=str(state),hps_port=8765,allow_model=a.software_model))
path=R/'config.json'
if path.exists():
    backup=R/'config.before-radio.json'
    if backup.exists():p.error('config.before-radio.json already exists; preserve/remove that backup before reconfiguration')
    backup.write_bytes(path.read_bytes())
path.write_text(json.dumps(config,indent=2))
print('Configured local ESP32. Restart the dashboard server if it was already running. Choose Live devices, then Connect.')
print('Start the local HPS model separately for --software-model; otherwise an FPGA service is required.')
