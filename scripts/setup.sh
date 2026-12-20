#!/usr/bin/env bash
# Generate the test library, start the three servers and create the test account on each.
# Safe to run again: existing albums, accounts and libraries are left as they are.
set -euo pipefail
cd "$(dirname "$0")/.."

[ -f .env ] && set -a && . ./.env && set +a
BIND=${BIND:-127.0.0.1}
USER_NAME=${TEST_USER:-tape}
PASSWORD=${TEST_PASSWORD:-tapetest123}
ALBUMS=${ALBUMS:-48}
NAVIDROME=http://127.0.0.1:${NAVIDROME_PORT:-4533}
JELLYFIN=http://127.0.0.1:${JELLYFIN_PORT:-8096}
WEBDAV=http://127.0.0.1:${WEBDAV_PORT:-8090}

say() { printf '\n\033[1m%s\033[0m\n' "$*"; }
wait_for() {                                   # wait_for NAME URL
  for _ in $(seq 1 90); do curl -fs -o /dev/null "$2" && return 0; sleep 2; done
  echo "$1 did not come up at $2 — see: docker compose logs $1" >&2; exit 1
}
json() { python3 -c 'import json,sys; print(json.load(sys.stdin)'"$1"')'; }

say "1/4  Generating $ALBUMS test albums into ./music"
mkdir -p music data
docker compose --profile tools build -q fixtures
docker compose run --rm fixtures /music "$ALBUMS" | tail -n 3

say "2/4  Starting Navidrome, Jellyfin and WebDAV"
docker compose up -d navidrome jellyfin webdav

say "3/4  Navidrome: test account"
wait_for navidrome "$NAVIDROME/ping"
code=$(curl -s -o /dev/null -w '%{http_code}' -X POST "$NAVIDROME/auth/createAdmin" \
  -H 'Content-Type: application/json' -d "{\"username\":\"$USER_NAME\",\"password\":\"$PASSWORD\"}")
case $code in 200) echo "created $USER_NAME";; *) echo "already set up (HTTP $code)";; esac
curl -fs "$NAVIDROME/rest/startScan?u=$USER_NAME&p=$PASSWORD&v=1.16.1&c=setup&f=json" -o /dev/null && echo "library scan started"

say "4/4  Jellyfin: test account and music library"
wait_for jellyfin "$JELLYFIN/System/Info/Public"
AUTH='MediaBrowser Client="tapetape-test-servers", Device="setup", DeviceId="tapetape-test-servers-setup", Version="1"'
if [ "$(curl -fs "$JELLYFIN/System/Info/Public" | json '["StartupWizardCompleted"]')" = "False" ]; then
  curl -fs -X POST "$JELLYFIN/Startup/Configuration" -H 'Content-Type: application/json' \
    -d '{"UICulture":"en-US","MetadataCountryCode":"US","PreferredMetadataLanguage":"en"}'
  curl -fs "$JELLYFIN/Startup/User" -o /dev/null
  curl -fs -X POST "$JELLYFIN/Startup/User" -H 'Content-Type: application/json' -d "{\"Name\":\"$USER_NAME\",\"Password\":\"$PASSWORD\"}"
  curl -fs -X POST "$JELLYFIN/Startup/RemoteAccess" -H 'Content-Type: application/json' -d '{"EnableRemoteAccess":true,"EnableAutomaticPortMapping":false}'
  curl -fs -X POST "$JELLYFIN/Startup/Complete"
  echo "created $USER_NAME"
else
  echo "already set up"
fi
TOKEN=$(curl -fs -X POST "$JELLYFIN/Users/AuthenticateByName" -H "Authorization: $AUTH" -H 'Content-Type: application/json' \
  -d "{\"Username\":\"$USER_NAME\",\"Pw\":\"$PASSWORD\"}" | json '["AccessToken"]')
if curl -fs "$JELLYFIN/Library/VirtualFolders" -H "Authorization: $AUTH, Token=\"$TOKEN\"" | grep -q '"/music"'; then
  echo "music library already there"
else
  curl -fs -X POST "$JELLYFIN/Library/VirtualFolders?name=Music&collectionType=music&refreshLibrary=true" \
    -H "Authorization: $AUTH, Token=\"$TOKEN\"" -H 'Content-Type: application/json' \
    -d '{"LibraryOptions":{"PathInfos":[{"Path":"/music"}]}}'
  echo "music library added, scanning"
fi

wait_for webdav "$WEBDAV/" || true
HOST=localhost
[ "$BIND" = "0.0.0.0" ] && HOST=$( (ipconfig getifaddr en0 || hostname -I | cut -d' ' -f1) 2>/dev/null || echo "<this computer's IP>")
say "Ready. In TapeTape → Owner's manual → Music sources:"
cat <<INFO
  Music server (Navidrome)   http://$HOST:${NAVIDROME_PORT:-4533}
  WebDAV                     http://$HOST:${WEBDAV_PORT:-8090}/
  Media server (Jellyfin)    http://$HOST:${JELLYFIN_PORT:-8096}
  Username / password        $USER_NAME / $PASSWORD     (test values — local use only)
INFO
