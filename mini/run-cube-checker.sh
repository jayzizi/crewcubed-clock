#!/bin/sh
# Runs cube_checker.py on the Mac mini, every minute under launchd (ai.crewcubed.cube-checker).
# The organization key comes from the login Keychain (service crewcubed-org-key); the window of new
# coworkers starts where the last successful run of this job started, kept in STATE.
set -u
HERE=$(cd "$(dirname "$0")/.." && pwd)
STATE_DIR="$HOME/Library/Application Support/crewcubed-clock"
STATE="$STATE_DIR/last-run"
mkdir -p "$STATE_DIR"

CREWCUBED_ORG_KEY=$(security find-generic-password -s crewcubed-org-key -w 2>/dev/null) || {
    echo "$(date -u +%FT%TZ) No crewcubed-org-key in the Keychain: nothing done."
    exit 0
}
export CREWCUBED_ORG_KEY

until=$(date -u +%FT%TZ)
since=$(cat "$STATE" 2>/dev/null || true)
printf '%s ' "$until"
if /usr/bin/python3 -I "$HERE/cube_checker.py" --apply ${since:+--since "$since"} --until "$until"; then
    echo "$until" > "$STATE"
fi
