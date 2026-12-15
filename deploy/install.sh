#!/usr/bin/env bash
set -euo pipefail

cd /home/azureuser/boostmon
sudo mkdir -p /var/lib/boostmon
sudo chown azureuser:azureuser /var/lib/boostmon
python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
sudo cp deploy/boostmon.service /etc/systemd/system/boostmon.service
sudo systemctl daemon-reload
sudo systemctl enable boostmon
sudo systemctl restart boostmon
sleep 1
curl -fsS http://127.0.0.1:5000/health
echo
sudo systemctl is-active boostmon
