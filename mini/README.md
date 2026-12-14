# The cube checker on the Mac mini

GitHub skips most scheduled runs of this repo, so a cube picked in the phone app could wait hours
for its picture. On the Mac mini, launchd runs `cube_checker.py` every minute
(`ai.crewcubed.cube-checker`). The GitHub clock keeps running it too, as a backup; both are safe
together, since a coworker that already wears its picture is left alone.

Each run makes about 2 calls plus 1 per workspace of the Crew Cubed organization, and one more per
picture it changes. The organization API allows a key 120 calls a minute, so every minute is fine
up to about 100 client workspaces; past that, raise `StartInterval`.

## Install (Claude Code on the mini, with Jason's go)

    cd ~/crewcubed-clock && git pull
    sed -e "s#__REPO__#$PWD#" -e "s#__HOME__#$HOME#" mini/ai.crewcubed.cube-checker.plist > ~/Library/LaunchAgents/ai.crewcubed.cube-checker.plist
    launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/ai.crewcubed.cube-checker.plist

Jason stores the organization key himself, once, in the mini's login Keychain:

    security add-generic-password -a "$USER" -s crewcubed-org-key -w

(it asks for the key without showing it). Until then each run logs that the key is missing and
does nothing.

## Check, stop

    tail -5 ~/Library/Logs/crewcubed-cube-checker.log
    launchctl bootout gui/$(id -u)/ai.crewcubed.cube-checker
