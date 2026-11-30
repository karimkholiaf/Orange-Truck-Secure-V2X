# Automatic laptop pairing

Implemented 12 November 2026. The Pi runs pairing_service.py as uav on HTTPS port 18770. Enrollment requires a private random token and a pinned TLS certificate. Every laptop generates a distinct Ed25519 key. The supplied Pi SSH host key is pinned separately. Existing authorized_keys entries are preserved.

Client bootstrap: %LOCALAPPDATA%/OrangeTruck/pairing.json on Windows, ~/.config/OrangeTruck/pairing.json elsewhere, or ORANGE_TRUCK_PAIRING_FILE. This file is a credential: never include it in a public continuation ZIP. No password, private SSH key or vehicle AES key is distributed. Without the bundle, existing SSH behavior remains unchanged.

New-laptop private kit: install.py accepts the Project_Car_Dashboard directory as an optional argument; otherwise it requests that folder. It installs the private bundle and narrowly patches the existing dashboard. If the other chat has modified the connection code beyond recognition it fails rather than replacing that code. Then launch Orange Truck normally; Connect runs enrollment automatically. This authorizes Pi access only: DE10/HPS authentication, FPGA networking and local Python dependencies remain separate requirements.

Pi files: /home/uav/.config/orange-truck-pairing/{service.json,certificate.pem,certificate.key,pairing_service.py}. A preserved user crontab includes @reboot to start the service. A file lock prevents duplicate instances. Reboot startup is not yet physically tested.

Revocation: remove the relevant orange-truck-paired public-key line from ~/.ssh/authorized_keys. To stop further enrollments, stop pairing_service.py and remove only its tagged crontab line. Rotate the token in service.json and restart the service to revoke old pairing bundles; already-authorized SSH keys remain valid until removed. Update private bundles accordingly. Do not expose port 18770 to the internet.

Validation: fresh key enrolled and pinned SSH true passed; repeat SSH passed; wrong token returned 403, malformed key 400; temporary-home tests confirmed idempotency, original-entry preservation, mode600 and rejection of authorized_keys options. All 28 existing dashboard tests passed. No motor commands or reboot were issued. See results/pairing_checks.json.
