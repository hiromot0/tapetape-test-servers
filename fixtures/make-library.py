#!/usr/bin/env python3
"""Generate a self-made test music library (no third-party content).

Every album gets 2 short sine-tone tracks and a distinct, generated cover.
Cover placement rotates through the cases a real library has:
  folder    cover.jpg next to the songs
  embedded  picture inside each song only
  both      folder image and embedded picture
  none      no picture anywhere
  large     a 3000 px folder.png
Formats rotate mp3 / flac / m4a. Some names are CJK, some very long.

Albums that already exist are left alone, so running it again is cheap.
Everything it writes is generated here, so the output is free to share (CC0).

usage: make-library.py OUT_DIR [ALBUM_COUNT]
"""
import colorsys, math, os, random, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1]
COUNT = int(sys.argv[2]) if len(sys.argv) > 2 else 48
MODES = ["folder", "embedded", "both", "none", "large"]
FORMATS = ["mp3", "flac", "m4a"]
NAMES = ["Harbour Lights", "Night Drive", "Paper Moon", "Glass Garden", "Slow Static", "夏の終わり", "雨天日记", "Copper Sky",
         "Low Tide", "Velvet Room", "北风", "Signal Fire", "Morning Tape", "An Unusually Long Album Title That Keeps Going On", "Polaroid",
         "Neon Rain", "Driftwood", "月光", "Kite Season", "Echo Park"]
ARTISTS = ["Coastline", "The Pale Hours", "Mika Sato", "Kestrel", "林晓", "Orchard", "Fieldnotes", "Juniper & Ash"]


def font(size):
    for path in ["/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",       # Debian fonts-noto-cjk (the container)
                 "/System/Library/Fonts/Hiragino Sans GB.ttc", "/System/Library/Fonts/Helvetica.ttc"]:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def cover(n, title, artist, side):
    rnd = random.Random(n)
    h = rnd.random()
    a = tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h, 0.55, 0.95))
    b = tuple(int(c * 255) for c in colorsys.hsv_to_rgb((h + 0.35) % 1, 0.7, 0.45))
    img = Image.new("RGB", (side, side), a)
    d = ImageDraw.Draw(img)
    for y in range(side):                                   # vertical gradient
        t = y / side
        d.line([(0, y), (side, y)], fill=tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3)))
    for _ in range(6):                                      # a few shapes so every cover looks different
        x, y, r = rnd.random() * side, rnd.random() * side, (0.08 + rnd.random() * 0.25) * side
        fill = tuple(int(c * 255) for c in colorsys.hsv_to_rgb(rnd.random(), 0.6, 1))
        if rnd.random() < 0.5:
            d.ellipse([x - r, y - r, x + r, y + r], fill=fill)
        else:
            d.polygon([(x + r * math.cos(k * 2.1 + n), y + r * math.sin(k * 2.1 + n)) for k in range(3)], fill=fill)
    d.rectangle([0, side * 0.72, side, side], fill=(245, 242, 232))
    d.text((side * 0.06, side * 0.75), title[:28], font=font(int(side * 0.075)), fill=(20, 20, 24))
    d.text((side * 0.06, side * 0.86), artist, font=font(int(side * 0.05)), fill=(90, 90, 96))
    return img


def tone(path, hertz, seconds, fmt, picture):
    args = ["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency={hertz}:duration={seconds}"]
    if picture:
        args += ["-i", picture, "-map", "0:a", "-map", "1:v", "-disposition:v", "attached_pic"]
        args += ["-c:v", "mjpeg"] if fmt != "m4a" else ["-c:v", "copy"]
    codec = {"mp3": ["-c:a", "libmp3lame", "-b:a", "96k", "-id3v2_version", "3"], "flac": ["-c:a", "flac"], "m4a": ["-c:a", "aac", "-b:a", "96k"]}[fmt]
    return args + codec + path.meta + [path.file]


class Out:
    def __init__(self, file, meta): self.file, self.meta = file, meta


def main():
    os.makedirs(OUT, exist_ok=True)
    tmp = tempfile.mkdtemp()
    for n in range(COUNT):
        title = NAMES[n % len(NAMES)] + ("" if n < len(NAMES) else f" {n // len(NAMES) + 1}")
        artist, mode, fmt = ARTISTS[n % len(ARTISTS)], MODES[n % len(MODES)], FORMATS[n % len(FORMATS)]
        folder = os.path.join(OUT, artist, title)
        if os.path.isdir(folder) and len([f for f in os.listdir(folder) if f.endswith(f".{fmt}")]) == 2:
            continue
        os.makedirs(folder, exist_ok=True)
        art = cover(n, title, artist, 3000 if mode == "large" else 600)
        embedded = None
        if mode in ("folder", "both"):
            art.save(os.path.join(folder, "cover.jpg"), quality=88)
        if mode == "large":
            art.save(os.path.join(folder, "folder.png"))
        if mode in ("embedded", "both"):
            embedded = os.path.join(tmp, f"{n}.jpg")
            art.resize((500, 500)).save(embedded, quality=88)
        for t in range(2):
            meta = ["-metadata", f"title={title} {t + 1}", "-metadata", f"artist={artist}", "-metadata", f"album_artist={artist}",
                    "-metadata", f"album={title}", "-metadata", f"track={t + 1}/2", "-metadata", "date=2026"]
            out = Out(os.path.join(folder, f"{t + 1:02d} {title} {t + 1}.{fmt}"), meta)
            subprocess.run(tone(out, 220 + 40 * ((n + t) % 12), 4, fmt, embedded), check=True)
        print(f"{n + 1:3d}/{COUNT} {mode:8s} {fmt:4s} {artist} / {title}")


main()
