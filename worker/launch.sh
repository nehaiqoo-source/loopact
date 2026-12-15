#!/bin/sh
set -eu
cd /opt/loopact
if getent passwd 47291 >/dev/null; then echo 'Choose an unused service UID.'; exit 1; fi
test -s tick.key
test -f check.py
chown root:root loopact.service check.py
chmod 644 loopact.service check.py
touch worker.lock worker.log
chmod 600 tick.key worker.lock worker.log
chown 47291:47291 worker.lock
chown root:47291 tick.key
chmod 640 tick.key
systemd-analyze verify /opt/loopact/loopact.service
systemctl enable /opt/loopact/loopact.service
systemctl daemon-reload
systemctl restart loopact.service
systemctl is-enabled loopact.service
systemctl is-active loopact.service
