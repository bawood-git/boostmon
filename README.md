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
| GET | `/health` | `{"status":"ok","service":"boostmon"}` |
| GET | `/api/v1` | service name and version |

## VM

`azure/deploy.ps1` copies this app to `boostmon01` and restarts the `boostmon` systemd service. The Azure network security group still has to allow inbound TCP 5000 before the API is reachable from the internet.
