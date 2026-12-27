#!/bin/sh
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ -x "$root/.venv/bin/python" ]; then
    exec "$root/.venv/bin/python" "$root/run.py" "$@"
fi
for py in python3 python3.13 python3.12 python3.11 python3.10; do
    if "$py" -c 'import sys, PIL; assert sys.version_info >= (3,10)' 2>/dev/null; then
        exec "$py" "$root/run.py" "$@"
    fi
done
echo 'Use Python 3.10+ and install requirements.txt first. See README.md.' >&2
exit 1
