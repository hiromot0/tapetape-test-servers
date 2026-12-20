# tapetape-test-servers

Three throwaway music servers with a generated test library, for testing
TapeTape's server sources without touching anyone's real music:

| Source in TapeTape | Server | Address (default) |
| --- | --- | --- |
| Music server (Subsonic) | Navidrome 0.65 | `http://localhost:4533` |
| Media server | Jellyfin 12.4 | `http://localhost:8096` |
| WebDAV | rclone `serve webdav` (read-only) | `http://localhost:8090` |

One test account on all three: **`tape` / `tapetest123`** (change it in `.env`).

> **Status:** the pieces are checked one by one (compose file validates, image tags exist,
> scripts parse), but the whole setup has **not yet been run end to end**. If something
> fails, please open an issue with the output of `docker compose logs`.

## What you need

- Docker Desktop (or Docker Engine with the compose plugin)
- `curl` and `python3` (already on macOS)
- About 200 MB of disk for the images' working data; the generated library is small

## Start

```bash
cp .env.example .env      # optional: change ports, account, number of albums
./scripts/setup.sh
```

`setup.sh` generates the library into `./music`, starts the three servers, creates the
test account on Navidrome and Jellyfin, adds `./music` as a Jellyfin library and starts
a scan. It is safe to run again.

Then in TapeTape: **Owner's manual → Music sources →** pick a server type and enter the
address and account above. In the iOS Simulator, `localhost` reaches your Mac.

### Testing on a real iPhone

By default the servers only listen on `127.0.0.1`. To reach them from a phone on the same
Wi-Fi, set `BIND=0.0.0.0` in `.env`, run `docker compose up -d` again, and use your Mac's
LAN address (e.g. `http://192.168.1.20:4533`). Anyone on that network can then reach the
servers with the test account — switch back when you're done.

### Two servers of the same type

TapeTape lets you connect several servers of one type. The simplest way to try that here
is to add the same Navidrome twice under different addresses: `http://localhost:4533` and
`http://127.0.0.1:4533` count as two servers.

## The test library

`fixtures/make-library.py` writes `ALBUMS` albums of two short sine-tone tracks each, with
a generated cover. Formats rotate through mp3, flac and m4a, and cover placement rotates
through the cases real libraries have: a `cover.jpg` in the folder, a picture embedded in
the songs only, both, none at all, and an oversized 3000 px `folder.png`. Some names are
CJK, some very long. Everything is generated, so there is nothing to license from anyone.

## Reset

```bash
./scripts/reset.sh        # stops the servers and deletes ./music and ./data
```

## License

Scripts and config: MIT (see `LICENSE`). The generated audio and images are
dedicated to the public domain (CC0 1.0).
