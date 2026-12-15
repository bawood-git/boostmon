# boostmon

JSON API for the boostmon lab. The process listens on port 5000.

## Run locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m flask --app app run --debug
```

## Endpoints

| Method | Path | Body |
| --- | --- | --- |
| GET | `/` | service name and links |
| GET | `/health` | `{"status":"ok","service":"boostmon","database":"ok"}` |
| GET | `/api/v1` | service name, version, and links |
| POST | `/api/v1/ledger` | one device or `{"devices":[...]}` |
| GET | `/api/v1/ledger` | latest row per pack; `?history=1` for the log |
| POST | `/api/v1/system-health` | kiosk snapshot or one sample |
| GET | `/api/v1/system-health` | latest sample per source and subject |

The ChargeBank emulator in job-fit can post its device list to the ledger and its kiosk map to system health. A ledger row is pack id, `available` or `activated`, site, bay, charge, and rental. A health row is the host or a kiosk (`online` or `offline`) plus the reader state.

SQLite is the lab database until a Postgres resource replaces it. Locally the file is `instance/boostmon.db`. On the VM it is `/var/lib/boostmon/boostmon.db` (`BOOSTMON_DB`), outside the git checkout, so a deploy does not delete it. `ledger` and `system_health` are created when the app starts.

## Deploy

Push `main`, then from the `azure` folder run `.\deploy.ps1`. The VM checks out `origin/main` in `/home/azureuser/boostmon` and `deploy/install.sh` refreshes the virtualenv and restarts the `boostmon` service. Edits made on the VM are discarded on the next deploy.
