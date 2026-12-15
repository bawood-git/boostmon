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

## Deploy

Push `main`, then from the `azure` folder run `.\deploy.ps1`. The VM checks out `origin/main` in `/home/azureuser/boostmon` and `deploy/install.sh` refreshes the virtualenv and restarts the `boostmon` service. Edits made on the VM are discarded on the next deploy.
