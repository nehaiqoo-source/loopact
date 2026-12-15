#!/bin/sh
set -eu
cd /opt/loopact
umask 077
# A dedicated numeric UID needs no system account or changes outside this directory.
if getent passwd 47291 >/dev/null; then echo 'Choose an unused service UID.'; exit 1; fi
chmod 751 .
chmod 755 check.py start.sh
touch worker.lock
chown 47291:47291 tick.key worker.lock
chmod 600 tick.key worker.lock
nohup setpriv --reuid=47291 --regid=47291 --clear-groups --no-new-privs /bin/sh /opt/loopact/start.sh </dev/null >>worker.log 2>&1 &
echo $! > worker.pid
