#!/bin/sh
root=$(CDPATH='' cd "$(dirname "$0")" && pwd) || exit 1
export PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}"
exec python3 -m src "$@"
