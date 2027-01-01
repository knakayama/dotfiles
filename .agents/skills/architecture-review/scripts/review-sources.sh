#!/bin/sh
set -eu

# Only an explicit sync may let uv fetch a missing interpreter.
if [ "${1-}" != sync ]; then
    export UV_OFFLINE=1
fi

script_dir=$(dirname "$0")
exec uv run --no-config --no-env-file --no-project --isolated --python '>=3.15' \
    python -I "$script_dir/sync-knowledge.py" "$@"
