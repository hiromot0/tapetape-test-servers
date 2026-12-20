#!/usr/bin/env bash
# Stop the servers and delete everything they stored (accounts, scans). Keeps ./music unless you pass --music.
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose down
rm -rf data
[ "${1:-}" = "--music" ] && rm -rf music
echo "Reset. Run scripts/setup.sh to start fresh."
