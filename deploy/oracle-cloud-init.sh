#!/bin/bash
# Start-up script (cloud-init user data) for an Oracle Cloud Always Free Ubuntu ARM server.
# Installs Docker, builds the app from the public GitHub repo and serves it on port 80.
# Log: /var/log/squat-check-setup.log
set -euxo pipefail
exec > /var/log/squat-check-setup.log 2>&1

# Oracle's Ubuntu images block every inbound port except 22 in iptables, even when the network allows it.
iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT
netfilter-persistent save || true

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y docker.io git
systemctl enable --now docker

rm -rf /opt/squat-check
git clone --depth 1 https://github.com/guptakumarankit786-cpu/ai-squat-analysis /opt/squat-check
docker build -t squat-check /opt/squat-check
docker rm -f squat-check || true
# Job files live in a named volume so a container rebuild keeps results until the 24 h sweep.
docker run -d --name squat-check --restart unless-stopped -p 80:7860 -v squat-data:/home/user/app/data squat-check
echo "SETUP DONE"
