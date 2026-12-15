#!/bin/sh
set -eu
cd /opt/loopact
umask 077
export HOME=/opt/loopact TMPDIR=/opt/loopact PYTHONDONTWRITEBYTECODE=1
exec flock -n worker.lock python3 -B check.py
