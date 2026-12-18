#!/usr/bin/env python3
"""The Movie Studio tool, for the movie-studio skills.

Plain Python 3.9 or newer, with nothing to install. The cut and the poster use ffmpeg (free).

  studio.py doctor                           what this computer has: ffmpeg, fonts, a free voice
  studio.py new "Last Call" --genre action   a folder for the movie (it becomes the one you're on)
  studio.py genres [action]                  the genres: the look, the cards, the music and the roles
  studio.py cast                             checks and copies the photos in cast.json; the cast sheet
  studio.py script                           the trailer scene by scene from trailer.json; the storyboard
  studio.py shots [--no-stills]              every picture, clip, voice line and song to make: shots.json
  studio.py check                            what's filmed and recorded, what's missing; a contact sheet
  studio.py voice --say                      a free draft of the voiceover in the Mac's own voice
  studio.py cut                              the trailer: every scene, the cards, the voice and the music
  studio.py poster [--art file | --frame 4]  the movie poster
  studio.py status                           the movie you're on, and what's next

Add --movie FOLDER to any command to work on another movie.
"""

import argparse
import glob
import html
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
FPS = 24
SIZES = {"16:9": (1920, 1080), "9:16": (1080, 1920)}
TYPES = ("logo", "card", "shot", "title", "end")
DEFAULT_SEC = {"logo": 3.0, "card": 2.0, "shot": 3.0, "title": 4.0, "end": 4.0}
LIMITS = {"logo": (1.5, 6.0), "card": (1.0, 6.0), "shot": (1.0, 15.0), "title": (2.0, 8.0), "end": (2.0, 10.0)}
RESOLUTIONS = ("480p", "720p", "1080p")
WPS = 2.4          # trailer narration: words a second
VO_AT = 0.25       # a voice line starts this long into its scene
CLIP_MIN, CLIP_MAX = 4, 15
AUDIO_EXT = (".wav", ".mp3", ".m4a", ".aac", ".aiff", ".aif", ".caf", ".ogg", ".opus", ".flac")
VIDEO_EXT = (".mp4", ".mov", ".m4v", ".webm", ".mkv")
STILL_EXT = (".png", ".jpg", ".jpeg", ".webp")
PHOTO_EXT = STILL_EXT + (".heic", ".heif", ".gif", ".bmp", ".tif", ".tiff", ".avif")
ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS)]

NO_FFMPEG = ("The cut and the poster need ffmpeg, a free video tool, and it isn't on this computer. "
             "Mac with Homebrew: brew install ffmpeg. Windows: winget install --id Gyan.FFmpeg. "
             "Linux: sudo apt install ffmpeg. Then run doctor again.")


# ---------------------------------------------------------------- small helpers

def out(tag, msg=""):
    print(f"{tag:<10} {msg}".rstrip())


def die(msg):
    print(f"STOP       {msg}")
    sys.exit(1)


def read_json(path):
    path = Path(path)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        die(f"There's no {path.name} in {path.parent}.")
    except json.JSONDecodeError as e:
        die(f"{path.name} isn't valid JSON (line {e.lineno}, column {e.colno}): {e.msg}.")


def dumps(o, ind=0):
    """JSON with two-space indents that keeps short lists like ["ava", "ben"] on one line."""
    sp = "  " * ind
    if isinstance(o, dict):
        if not o:
            return "{}"
        return "{\n" + ",\n".join(f"{sp}  {json.dumps(str(k), ensure_ascii=False)}: {dumps(v, ind + 1)}"
                                  for k, v in o.items()) + "\n" + sp + "}"
    if isinstance(o, list):
        if not o:
            return "[]"
        flat = json.dumps(o, ensure_ascii=False)
        if all(not isinstance(x, (dict, list)) for x in o) and len(flat) <= 72:
            return flat
        return "[\n" + ",\n".join(f"{sp}  {dumps(x, ind + 1)}" for x in o) + "\n" + sp + "]"
    return json.dumps(o, ensure_ascii=False)


def write_json(path, data):
    Path(path).write_text(dumps(data) + "\n", encoding="utf-8")


def ascii_id(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def slugify(s):
    return ascii_id(s)[:48].strip("-") or "movie"


def mmss(t):
    m, s = divmod(int(round(max(0.0, t))), 60)
    return f"{m}:{s:02d}"


def mmss_f(t):
    """Like mmss, with the half second kept (0:08.5) when the music needs to hit it."""
    t = max(0.0, t)
    if abs(t - round(t)) < 0.05:
        return mmss(t)
    m, s = divmod(t, 60)
    return f"{int(m)}:{s:04.1f}"


def sentence(s):
    s = str(s or "").strip()
    if s and s[-1] not in ".!?\"'":
        s += "."
    return s


def cap(s):
    s = str(s or "").strip()
    return s[:1].upper() + s[1:]


def a_kind(G):
    """'an action movie', 'a heist movie': the genre as it reads in a prompt."""
    k = G.get("kind") or G["name"].lower()
    return ("an " if k[:1].lower() in "aeiou" else "a ") + k


def words(s):
    return len(re.findall(r"[A-Za-z0-9']+", str(s or "")))


def col(c, alpha=None):
    c = str(c or "#FFFFFF").strip()
    v = "0x" + c.lstrip("#").upper() if c.startswith("#") else c
    return f"{v}@{alpha}" if alpha is not None else v


def q(expr):
    s = str(expr)
    return f"'{s}'" if any(ch in s for ch in ",;[]") else s


def rel(movie, p):
    try:
        return Path(p).resolve().relative_to(movie.resolve()).as_posix()
    except ValueError:
        return str(p)


def resolve_path(movie, p):
    pp = Path(str(p)).expanduser()
    if pp.is_absolute():
        return pp
    a = movie / pp
    return a if a.exists() else (Path.cwd() / pp)


def newest(folder, stem, exts):
    """The newest file called stem.<any of exts> in folder: the last one you made wins."""
    best = None
    for p in Path(folder).glob(stem + ".*"):
        if p.suffix.lower() in exts and p.is_file():
            if best is None or p.stat().st_mtime > best.stat().st_mtime:
                best = p
    return best


_GENRES = None


def genres():
    global _GENRES
    if _GENRES is None:
        _GENRES = read_json(HERE / "genres.json")
    return _GENRES


# ---------------------------------------------------------------- where movies live

def studio_home():
    env = os.environ.get("STUDIO_HOME")
    if env:
        return Path(env).expanduser()
    for d in ("Movies", "Videos"):
        if (Path.home() / d).is_dir():
            return Path.home() / d / "Movie Studio"
    return Path.home() / "Movie Studio"


def set_current(folder):
    h = studio_home()
    h.mkdir(parents=True, exist_ok=True)
    (h / ".current").write_text(str(Path(folder).resolve()), encoding="utf-8")


def resolve_movie(args, must=True):
    if getattr(args, "movie", None):
        p = Path(args.movie).expanduser().resolve()
        if p.is_file():
            p = p.parent
        if not p.is_dir():
            die(f"There's no folder {p}.")
        return p
    cwd = Path.cwd()
    if (cwd / "trailer.json").exists() or (cwd / "cast.json").exists():
        return cwd
    cur = studio_home() / ".current"
    if cur.exists():
        p = Path(cur.read_text(encoding="utf-8").strip())
        if p.is_dir():
            return p
    if must:
        die('There\'s no movie yet. Start one: studio.py new "Your Title" --genre action')
    return None


def fresh_work(movie, name=".studio-work"):
    w = movie / name
    if w.exists():
        shutil.rmtree(w, ignore_errors=True)
    w.mkdir(parents=True)
    return w


# ---------------------------------------------------------------- ffmpeg

_FF = None


def ffmpeg(required=True):
    global _FF
    if _FF:
        return _FF
    cands = [os.environ.get("STUDIO_FFMPEG"), shutil.which("ffmpeg")]
    try:
        import imageio_ffmpeg  # optional: pip install imageio-ffmpeg
        cands.append(imageio_ffmpeg.get_ffmpeg_exe())
    except Exception:
        pass
    cands += ["/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg", "/usr/bin/ffmpeg"]
    cands += sorted(glob.glob(str(Path.home() / ".nvm/versions/node/*/bin/ffmpeg")), reverse=True)
    for c in cands:
        if c and Path(c).is_file() and os.access(c, os.X_OK):
            _FF = c
            return c
    if required:
        die(NO_FFMPEG)
    return None


def run_ff(args, what, cwd=None):
    cmd = [ffmpeg(), "-hide_banner", "-loglevel", "error", "-y"] + [str(a) for a in args]
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, errors="replace")
    if r.returncode != 0:
        tail = "\n".join(r.stderr.strip().splitlines()[-6:])
        die(f"ffmpeg couldn't {what}.\n{tail}")
    return r


_PROBES = {}


def probe(path):
    key = (str(path), Path(path).stat().st_mtime if Path(path).exists() else 0)
    if key in _PROBES:
        return _PROBES[key]
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path)], capture_output=True, text=True, errors="replace")
    s = r.stderr
    info = {"duration": 0.0, "width": 0, "height": 0, "video": False, "audio": False}
    m = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", s)
    if m:
        info["duration"] = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    for line in s.splitlines():
        if "Stream #" not in line:
            continue
        if "Video:" in line and not info["video"] and "attached pic" not in line:
            m2 = re.search(r"[ ,](\d{2,5})x(\d{2,5})(?=[ ,\[]|$)", line)
            if m2:
                info["width"], info["height"] = int(m2.group(1)), int(m2.group(2))
                info["video"] = True
        elif "Audio:" in line:
            info["audio"] = True
    rot = re.search(r"rotation of (-?\d+(?:\.\d+)?) degrees", s)
    if rot and round(abs(float(rot.group(1)))) % 180 == 90:
        info["width"], info["height"] = info["height"], info["width"]
    _PROBES[key] = info
    return info


_SPANS = {}


def speech_span(path):
    """Where the talking starts and stops in a voice file, in seconds. AI voices and voice memos often come
    with silence before and after the words (Higgsfield's voice lines do): that silence doesn't count."""
    key = (str(path), Path(path).stat().st_mtime if Path(path).exists() else 0)
    if key in _SPANS:
        return _SPANS[key]
    d = probe(path)["duration"]
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path), "-af", "silencedetect=n=-45dB:d=0.12",
                        "-f", "null", "-"], capture_output=True, text=True, errors="replace")
    gaps, start = [], None
    for m in re.finditer(r"silence_(start|end): (-?\d+(?:\.\d+)?)", r.stderr):
        if m.group(1) == "start":
            start = max(0.0, float(m.group(2)))
        elif start is not None:
            gaps.append((start, float(m.group(2))))
            start = None
    if start is not None:
        gaps.append((start, d))
    lead, last = 0.0, d
    if gaps and gaps[0][0] <= 0.05:
        lead = gaps[0][1]
    if gaps and gaps[-1][1] >= d - 0.3 and gaps[-1][0] > lead:
        last = gaps[-1][0]
    span = (lead, last) if last - lead >= 0.2 else (0.0, d)
    _SPANS[key] = span
    return span


def voice_event(path):
    """A voice line for the mix, from just before its first word to just after its last, so it starts on
    its cue whatever silence the file starts with."""
    lead, last = speech_span(path)
    ss = max(0.0, lead - 0.05)
    return {"path": path, "vol": 1.0, "kind": "voice", "ss": ss, "dur": last - ss + 0.15}


_LOUD = {}


def loudness(path, ss=None, dur=None):
    """Integrated loudness (LUFS) of a sound, or of the part of a clip that's used. None if it's silent."""
    p = Path(path)
    key = (str(p), p.stat().st_mtime if p.exists() else 0, ss, dur)
    if key in _LOUD:
        return _LOUD[key]
    cmd = [ffmpeg(), "-hide_banner", "-nostats"]
    if ss is not None:
        cmd += ["-ss", f"{ss:.3f}"]
    if dur is not None:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-i", str(p), "-vn", "-af", "ebur128=framelog=quiet", "-f", "null", "-"]
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    m = re.findall(r"I:\s+(-?[\d.]+|-inf) LUFS", r.stderr)
    v = float(m[-1]) if m and m[-1] != "-inf" else None
    if v is not None and v < -60:
        v = None
    _LOUD[key] = v
    return v


def level_to(path, target, ss=None, dur=None):
    """The gain in dB that brings a sound to the target loudness (never more than 20 dB either way)."""
    v = loudness(path, ss, dur)
    if v is None:
        return 0.0
    return max(-20.0, min(20.0, target - v))


def ff_features():
    ff = ffmpeg(required=False)
    if not ff:
        return None
    v = subprocess.run([ff, "-hide_banner", "-version"], capture_output=True, text=True, errors="replace").stdout
    f = subprocess.run([ff, "-hide_banner", "-filters"], capture_output=True, text=True, errors="replace").stdout
    e = subprocess.run([ff, "-hide_banner", "-encoders"], capture_output=True, text=True, errors="replace").stdout
    m = re.search(r"ffmpeg version (\S+)", v)
    ver = m.group(1) if m else "?"
    major = re.match(r"n?(\d+)", ver)
    return {
        "path": ff, "version": ver, "major": int(major.group(1)) if major else 0,
        "drawtext": " drawtext " in f, "sidechain": " sidechaincompress " in f, "loudnorm": " loudnorm " in f,
        "gradients": " gradients " in f, "x264": "libx264" in e, "aac": re.search(r"\baac\b", e) is not None,
    }


# ---------------------------------------------------------------- pictures

def image_size(path):
    """Width and height of a PNG, JPEG, GIF or WebP, read from the file itself."""
    try:
        with open(path, "rb") as f:
            d = f.read(4 * 1024 * 1024)
    except OSError:
        return None
    if d[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", d[16:24])
    if d[:6] in (b"GIF87a", b"GIF89a"):
        return struct.unpack("<HH", d[6:10])
    if d[:4] == b"RIFF" and d[8:12] == b"WEBP":
        kind = d[12:16]
        if kind == b"VP8X":
            return 1 + int.from_bytes(d[24:27], "little"), 1 + int.from_bytes(d[27:30], "little")
        if kind == b"VP8 ":
            w, h = struct.unpack("<HH", d[26:30])
            return w & 0x3FFF, h & 0x3FFF
        if kind == b"VP8L":
            b = int.from_bytes(d[21:25], "little")
            return (b & 0x3FFF) + 1, ((b >> 14) & 0x3FFF) + 1
        return None
    if d[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(d):
            if d[i] != 0xFF:
                i += 1
                continue
            mk = d[i + 1]
            if mk in (0xD8, 0x01) or 0xD0 <= mk <= 0xD7 or mk == 0xFF:
                i += 1 if mk == 0xFF else 2
                continue
            seg = struct.unpack(">H", d[i + 2:i + 4])[0]
            if 0xC0 <= mk <= 0xCF and mk not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", d[i + 5:i + 9])
                return w, h
            i += 2 + seg
    return None


def any_image_size(path):
    s = image_size(path)
    if s:
        return s
    if shutil.which("sips"):
        r = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(path)], capture_output=True, text=True)
        w = re.search(r"pixelWidth: (\d+)", r.stdout)
        h = re.search(r"pixelHeight: (\d+)", r.stdout)
        if w and h:
            return int(w.group(1)), int(h.group(1))
    if ffmpeg(required=False):
        i = probe(path)
        if i["width"]:
            return i["width"], i["height"]
    return None


def convert_photo(src, dst, max_side=2048):
    """Copies a photo to dst as a JPEG no bigger than max_side (HEIC from an iPhone too, on a Mac)."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    ext = src.suffix.lower()
    size = any_image_size(src)
    big = (max(size) > max_side) if size else True
    if ext in (".jpg", ".jpeg") and size and not big:
        shutil.copyfile(src, dst)
        return
    if shutil.which("sips"):
        cmd = ["sips", "-s", "format", "jpeg", "-s", "formatOptions", "90"]
        if big:
            cmd += ["-Z", str(max_side)]
        r = subprocess.run(cmd + [str(src), "--out", str(dst)], capture_output=True, text=True)
        if r.returncode == 0 and dst.exists() and dst.stat().st_size > 0:
            return
    if ffmpeg(required=False):
        r = subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-frames:v", "1",
                            "-vf", f"scale='min({max_side},iw)':'min({max_side},ih)':force_original_aspect_ratio=decrease",
                            "-q:v", "3", str(dst)], capture_output=True, text=True, errors="replace")
        if r.returncode == 0 and dst.exists() and dst.stat().st_size > 0:
            return
    die(f"Couldn't read the photo {src.name}. Save it as a JPG or PNG and try again.")


# ---------------------------------------------------------------- fonts

_WIN = os.environ.get("WINDIR", "C:/Windows").replace("\\", "/") + "/Fonts/"
_MAC = "/System/Library/Fonts/Supplemental/"
FONT_FILES = {
    "impact": [_MAC + "Impact.ttf", _WIN + "impact.ttf"],
    "condensed": [_MAC + "DIN Condensed Bold.ttf", _MAC + "Arial Narrow Bold.ttf", _WIN + "ARIALNB.TTF", _WIN + "arialnb.ttf"],
    "narrow": [_MAC + "Arial Narrow.ttf", _WIN + "ARIALN.TTF", _WIN + "arialn.ttf"],
    "serif": [_MAC + "Times New Roman Bold.ttf", _MAC + "Georgia Bold.ttf", _WIN + "timesbd.ttf", _WIN + "georgiab.ttf"],
    "sans": [_MAC + "Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf", _WIN + "arialbd.ttf"],
    "black": [_MAC + "Arial Black.ttf", _WIN + "ariblk.ttf"],
    "light": [_MAC + "Arial.ttf", "/Library/Fonts/Arial.ttf", _WIN + "arial.ttf"],
}
FONT_NAMES = {  # looked for anywhere in the usual font folders (Linux, and fonts you've installed)
    "impact": ["Impact.ttf", "Anton-Regular.ttf", "LiberationSansNarrow-Bold.ttf", "DejaVuSansCondensed-Bold.ttf"],
    "condensed": ["LiberationSansNarrow-Bold.ttf", "DejaVuSansCondensed-Bold.ttf"],
    "narrow": ["LiberationSansNarrow-Regular.ttf", "DejaVuSansCondensed.ttf"],
    "serif": ["LiberationSerif-Bold.ttf", "DejaVuSerif-Bold.ttf"],
    "sans": ["LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf"],
    "black": ["LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf"],
    "light": ["LiberationSans-Regular.ttf", "DejaVuSans.ttf"],
}
FONT_NEXT = {"impact": "condensed", "condensed": "sans", "narrow": "light", "serif": "sans", "black": "sans",
             "light": "sans", "sans": None}
_FONT_INDEX = None
_FONT_FOUND = {}


def _font_index():
    global _FONT_INDEX
    if _FONT_INDEX is None:
        _FONT_INDEX = {}
        roots = ["/usr/share/fonts", "/usr/local/share/fonts", str(Path.home() / ".fonts"),
                 str(Path.home() / ".local/share/fonts"), str(Path.home() / "Library/Fonts"), "/Library/Fonts"]
        for root in roots:
            for dp, _dn, fn in os.walk(root):
                for f in fn:
                    if f.lower().endswith((".ttf", ".otf")):
                        _FONT_INDEX.setdefault(f.lower(), os.path.join(dp, f))
    return _FONT_INDEX


def find_font(kind, quiet=False):
    if kind in _FONT_FOUND:
        return _FONT_FOUND[kind]
    k = kind
    while k:
        for p in FONT_FILES.get(k, []):
            if Path(p).is_file():
                _FONT_FOUND[kind] = Path(p)
                return Path(p)
        idx = _font_index()
        for n in FONT_NAMES.get(k, []):
            if n.lower() in idx:
                _FONT_FOUND[kind] = Path(idx[n.lower()])
                return _FONT_FOUND[kind]
        k = FONT_NEXT.get(k)
    idx = _font_index()
    if idx:
        p = Path(sorted(idx.values())[0])
        _FONT_FOUND[kind] = p
        return p
    if quiet:
        return None
    die("There are no fonts this tool can use (.ttf). Put one in the movie folder and add it to trailer.json "
        'as "fonts": {"title": "my-font.ttf"}.')


class TTF:
    """Just enough of a TrueType font to measure text, so titles fit the frame exactly."""

    def __init__(self, path):
        self.upm, self.adv, self.cmap, self.ok = 1000, [], {}, False
        try:
            self._load(Path(path).read_bytes())
            self.ok = bool(self.adv and self.cmap)
        except Exception:
            self.ok = False

    def _load(self, d):
        base = struct.unpack(">I", d[12:16])[0] if d[:4] == b"ttcf" else 0
        n = struct.unpack(">H", d[base + 4:base + 6])[0]
        t = {}
        for i in range(n):
            r = base + 12 + 16 * i
            t[d[r:r + 4].decode("latin-1")] = struct.unpack(">II", d[r + 8:r + 16])
        ho = t["head"][0]
        self.upm = struct.unpack(">H", d[ho + 18:ho + 20])[0] or 1000
        hh = t["hhea"][0]
        nh = struct.unpack(">H", d[hh + 34:hh + 36])[0]
        mo = t["hmtx"][0]
        self.adv = [struct.unpack(">H", d[mo + 4 * i:mo + 4 * i + 2])[0] for i in range(nh)]
        co = t["cmap"][0]
        nsub = struct.unpack(">H", d[co + 2:co + 4])[0]
        best = None
        for i in range(nsub):
            pid, eid, off = struct.unpack(">HHI", d[co + 4 + 8 * i:co + 12 + 8 * i])
            fmt = struct.unpack(">H", d[co + off:co + off + 2])[0]
            score = {(3, 10): 4, (0, 4): 4, (3, 1): 3, (0, 3): 3}.get((pid, eid), 1 if pid == 0 else 0)
            if fmt in (4, 12) and (best is None or score > best[0]):
                best = (score, co + off, fmt)
        if not best:
            return
        _s, so, fmt = best
        if fmt == 4:
            segx2 = struct.unpack(">H", d[so + 6:so + 8])[0]
            seg = segx2 // 2
            ends = struct.unpack(f">{seg}H", d[so + 14:so + 14 + segx2])
            starts = struct.unpack(f">{seg}H", d[so + 16 + segx2:so + 16 + 2 * segx2])
            deltas = struct.unpack(f">{seg}h", d[so + 16 + 2 * segx2:so + 16 + 3 * segx2])
            rpos = so + 16 + 3 * segx2
            ros = struct.unpack(f">{seg}H", d[rpos:rpos + segx2])
            for k in range(seg):
                s, e, dl, ro = starts[k], ends[k], deltas[k], ros[k]
                if s == 0xFFFF:
                    continue
                for c in range(s, min(e, 0x2FFF) + 1):
                    if ro == 0:
                        g = (c + dl) & 0xFFFF
                    else:
                        gp = rpos + 2 * k + ro + 2 * (c - s)
                        g = struct.unpack(">H", d[gp:gp + 2])[0]
                        if g:
                            g = (g + dl) & 0xFFFF
                    if g:
                        self.cmap[c] = g
        else:
            ng = struct.unpack(">I", d[so + 12:so + 16])[0]
            for k in range(ng):
                s, e, g0 = struct.unpack(">III", d[so + 16 + 12 * k:so + 28 + 12 * k])
                for c in range(s, min(e, 0x2FFF) + 1):
                    self.cmap[c] = g0 + (c - s)

    def width(self, text, size):
        if not self.ok:
            return len(text) * size * 0.56
        tot = 0.0
        for ch in text:
            g = self.cmap.get(ord(ch))
            if g is None:
                tot += self.upm * 0.5
            else:
                tot += self.adv[g] if g < len(self.adv) else self.adv[-1]
        return tot * size / self.upm


_TTFS = {}


def ttf(path):
    key = str(path)
    if key not in _TTFS:
        _TTFS[key] = TTF(path)
    return _TTFS[key]


def fit(font, lines, max_w, max_size, min_size=10):
    w1 = max((ttf(font).width(l, 100) for l in lines if l), default=0) / 100
    if w1 <= 0:
        return int(max_size)
    return int(max(min_size, min(max_size, max_w / (w1 * 1.03))))


def wrap(font, text, size, max_w):
    """Lines that fit max_w. Runs of spaces are kept inside a line (the gaps in a credits block)."""
    lines, cur = [], ""
    for gap, w in re.findall(r"( *)(\S+)", str(text)):
        t = (cur + (gap or " ") + w) if cur else w
        if cur and ttf(font).width(t, size) > max_w:
            lines.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def split_title(title, font, max_w, max_size, max_lines=2):
    """The title on one line if it's big enough there, or on 2 (or 3, on a tall frame) balanced lines."""
    from itertools import combinations
    ws = title.split()
    best = ([title], fit(font, [title], max_w, max_size))
    if len(ws) < 2 or best[1] >= max_size * 0.72:
        return best
    for n in range(2, min(max_lines, len(ws)) + 1):
        for cuts in combinations(range(1, len(ws)), n - 1):
            edges = (0,) + cuts + (len(ws),)
            lines = [" ".join(ws[edges[i]:edges[i + 1]]) for i in range(n)]
            size = fit(font, lines, max_w, max_size)
            if size > best[1] * 1.15:
                best = (lines, size)
    return best


def spaced(s):
    """Wide letter spacing for small credit lines."""
    return "   ".join(" ".join(list(w)) for w in str(s).split())


class Ink:
    """Writes the text and fonts drawtext reads into the work folder, so no path needs escaping."""

    def __init__(self, work):
        self.work = Path(work)
        self.n = 0
        self.fonts = {}
        (self.work / "f").mkdir(parents=True, exist_ok=True)

    def font(self, path):
        key = str(path)
        if key not in self.fonts:
            name = f"f/{len(self.fonts) + 1}{Path(key).suffix.lower() or '.ttf'}"
            shutil.copyfile(key, self.work / name)
            self.fonts[key] = name
        return self.fonts[key]

    def draw(self, text, font, size, color, x, y, alpha=None, shadow=0, box=False):
        self.n += 1
        tf = f"t{self.n:03d}.txt"
        (self.work / tf).write_text(str(text), encoding="utf-8")
        parts = [f"fontfile={self.font(font)}", f"textfile={tf}", "expansion=none", f"fontsize={q(size)}",
                 f"fontcolor={color}", f"x={q(x)}", f"y={q(y)}"]
        if shadow:
            parts += ["shadowcolor=black@0.65", f"shadowx={shadow}", f"shadowy={shadow}"]
        if alpha is not None:
            parts.append(f"alpha={q(alpha)}")
        if box:
            parts += ["box=1", "boxcolor=black@0.6", "boxborderw=6"]
        return "drawtext=" + ":".join(parts)


# ---------------------------------------------------------------- the cast

def load_cast(movie, need=False):
    p = movie / "cast.json"
    if not p.exists():
        if need:
            die("There's no cast.json in the movie folder yet: write the cast first.")
        return []
    data = read_json(p)
    people = data.get("people", []) if isinstance(data, dict) else data
    if not isinstance(people, list):
        die('cast.json needs a "people" list.')
    cast, seen = [], set()
    for i, raw in enumerate(people, 1):
        if not isinstance(raw, dict):
            die(f"cast.json: person {i} should be an object with a name and a photo.")
        name = str(raw.get("name") or "").strip()
        if not name:
            die(f"cast.json: person {i} has no name.")
        pid = ascii_id(raw.get("id") or name.split()[0]) or f"p{i}"
        if pid in seen:
            if raw.get("id"):
                die(f'cast.json: two people have the id "{pid}". Give each one a different id.')
            pid = ascii_id(name) or f"p{i}"
            if pid in seen:
                pid = f"{pid}-{i}"
        seen.add(pid)
        photos = raw.get("photos") or raw.get("photo") or []
        if isinstance(photos, str):
            photos = [photos]
        cast.append({
            "id": pid, "name": name, "first": name.split()[0],
            "character": str(raw.get("character") or "").strip(),
            "role": str(raw.get("role") or "").strip(),
            "why": str(raw.get("why") or "").strip(),
            "line": str(raw.get("line") or "").strip(),
            "costume": str(raw.get("costume") or "").strip(),
            "star": bool(raw.get("star")),
            "photos": [str(x) for x in photos if str(x).strip()],
        })
    if need and not cast:
        die("cast.json has nobody in it yet.")
    cast.sort(key=lambda c: 0 if c["star"] else 1)
    return cast


def cast_photos(movie, person):
    return [p for p in (movie / "photos" / f"{person['id']}-{k}.jpg" for k in (1, 2, 3)) if p.exists()]


def find_person(word, cast):
    w = str(word).strip().lower()
    for c in cast:
        if w in (c["id"], c["first"].lower(), c["name"].lower()):
            return c
    a = ascii_id(w)
    for c in cast:
        if a and a in (c["id"], ascii_id(c["first"]), ascii_id(c["name"])):
            return c
    return None


def studio_name(t, cast):
    if t.get("studio"):
        return str(t["studio"])
    if len(cast) > 1:
        return "Group Chat Pictures"
    if cast:
        return f"{cast[0]['first']} Pictures"
    return "Movie Studio Pictures"


# ---------------------------------------------------------------- the trailer

def load_trailer(movie, cast, fix_ids=True):
    path = movie / "trailer.json"
    raw = read_json(path)
    if not isinstance(raw, dict):
        die("trailer.json should be an object with a title and scenes.")
    errors, warns = [], []
    G = genres()
    t = {
        "title": str(raw.get("title") or "").strip(),
        "tagline": str(raw.get("tagline") or "").strip(),
        "genre": str(raw.get("genre") or "action").strip().lower(),
        "format": str(raw.get("format") or "16:9").strip(),
        "resolution": str(raw.get("resolution") or "720p").strip().lower(),
        "studio": str(raw.get("studio") or "").strip(),
        "release": str(raw.get("release") or "").strip(),
        "director": str(raw.get("director") or "").strip(),
        "bars": bool(raw.get("bars")),
        "look": str(raw.get("look") or "").strip(),
        "accent": str(raw.get("accent") or "").strip(),
        "poster": str(raw.get("poster") or "").strip(),
        "fonts": raw.get("fonts") if isinstance(raw.get("fonts"), dict) else {},
        "music": str(raw.get("music") or "").strip(),
        "music_by": str(raw.get("music_by") if raw.get("music_by") is not None else "").strip(),
        "music_by_set": "music_by" in raw,
        "poster_art": str(raw.get("poster_art") or "").strip(),
    }
    if t["music"] and not resolve_path(movie, t["music"]).is_file():
        warns.append(f'Can\'t find the music "{t["music"]}". Check the path: until then the trailer has no music.')
    if not t["title"]:
        errors.append('trailer.json needs a "title".')
    if t["genre"] not in G:
        errors.append(f'"{t["genre"]}" isn\'t one of the genres. Pick one of: {", ".join(G)}.')
    if t["format"] not in SIZES:
        errors.append('"format" is "16:9" (YouTube, a TV) or "9:16" (phones: Reels, TikTok, Shorts).')
    if t["resolution"] not in RESOLUTIONS:
        errors.append('"resolution" is "480p" (a cheap draft), "720p" or "1080p".')
    if t["accent"] and not re.fullmatch(r"#[0-9A-Fa-f]{6}", t["accent"]):
        errors.append('"accent" is a colour like "#F0A53C".')
    for key, lo, hi, default in (("scene_sound", 0.0, 1.0, 0.5), ("music_volume", 0.0, 2.0, 1.0),
                                 ("music_from", 0.0, 600.0, 0.0)):
        v = raw.get(key, default)
        try:
            v = float(v)
            if not lo <= v <= hi:
                raise ValueError
        except (TypeError, ValueError):
            errors.append(f'"{key}" is a number from {lo:g} to {hi:g}.')
            v = default
        t[key] = v

    rs = raw.get("scenes") or []
    if not isinstance(rs, list):
        errors.append('"scenes" should be a list.')
        rs = []
    used = set()
    for s in rs:
        if isinstance(s, dict) and s.get("id") is not None:
            try:
                used.add(int(s["id"]))
            except (TypeError, ValueError):
                pass
    nxt = max(used, default=0) + 1
    changed, seen, scenes = False, set(), []
    for i, s in enumerate(rs, 1):
        if not isinstance(s, dict):
            errors.append(f"Scene {i} should be an object.")
            continue
        sid = s.get("id")
        if sid is None:
            sid = nxt
            nxt += 1
            s["id"] = sid
            changed = True
        try:
            sid = int(sid)
            if sid < 1 or isinstance(s.get("id"), bool):
                raise ValueError
        except (TypeError, ValueError):
            errors.append(f'Scene {i}: "id" should be a whole number.')
            continue
        if sid in seen:
            errors.append(f"Two scenes have the id {sid}. Each scene needs its own.")
            continue
        seen.add(sid)
        typ = str(s.get("type") or ("shot" if s.get("action") else "")).strip().lower()
        if typ not in TYPES:
            errors.append(f'Scene {sid}: "type" is one of {", ".join(TYPES)}.')
            continue
        try:
            sec = float(s.get("seconds", DEFAULT_SEC[typ]))
        except (TypeError, ValueError):
            errors.append(f'Scene {sid}: "seconds" should be a number.')
            continue
        lo, hi = LIMITS[typ]
        if not lo <= sec <= hi:
            errors.append(f"Scene {sid}: {sec:g} seconds is outside {lo:g} to {hi:g} for a {typ}.")
        sc = {"id": sid, "type": typ, "seconds": sec, "vo": str(s.get("vo") or "").strip(),
              "hush": bool(s.get("hush")), "beat": str(s.get("beat") or "").strip().lower(),
              "text": str(s.get("text") or "").strip(), "sub": str(s.get("sub") or "").strip(),
              "people": [], "line": "", "speaker": None, "name_card": None}
        try:
            sc["vo_at"] = float(s.get("vo_at", VO_AT))
        except (TypeError, ValueError):
            sc["vo_at"] = VO_AT
        if typ == "shot":
            sc["action"] = str(s.get("action") or "").strip()
            if not sc["action"]:
                errors.append(f'Scene {sid}: a shot needs an "action": what happens in it.')
            sc["place"] = str(s.get("place") or "").strip()
            sc["camera"] = str(s.get("camera") or "").strip()
            sc["sfx"] = str(s.get("sfx") or "").strip()
            sc["line"] = str(s.get("line") or "").strip()
            who = s.get("cast", s.get("who", []))
            if isinstance(who, str):
                who = [who]
            if not isinstance(who, list):
                who = []
            ppl = []
            for w in who:
                if str(w).strip().lower() in ("all", "everyone", "everybody", "the whole cast"):
                    ppl += [c["id"] for c in cast]
                    continue
                c = find_person(w, cast)
                if not c:
                    errors.append(f'Scene {sid}: "{w}" isn\'t in cast.json.')
                else:
                    ppl.append(c["id"])
            sc["people"] = list(dict.fromkeys(ppl))
            if s.get("speaker"):
                c = find_person(s["speaker"], cast)
                if not c:
                    errors.append(f'Scene {sid}: the speaker "{s["speaker"]}" isn\'t in cast.json.')
                sc["speaker"] = c["id"] if c else None
            elif sc["line"] and sc["people"]:
                sc["speaker"] = sc["people"][0]
            nc = s.get("name_card")
            if nc:
                if nc is True:
                    sc["name_card"] = sc["people"][0] if sc["people"] else None
                    if not sc["people"]:
                        warns.append(f"Scene {sid}: a name card needs someone in the shot.")
                else:
                    c = find_person(nc, cast)
                    if not c:
                        errors.append(f'Scene {sid}: the name card "{nc}" isn\'t in cast.json.')
                    sc["name_card"] = c["id"] if c else None
            try:
                sc["from"] = max(0.0, float(s.get("from", 0) or 0))
            except (TypeError, ValueError):
                errors.append(f'Scene {sid}: "from" is the second the clip starts at.')
                sc["from"] = 0.0
            snd = s.get("sound")
            if snd is True:
                snd = 1.0
            elif snd is False:
                snd = 0.0
            if snd is not None:
                try:
                    snd = float(snd)
                    if not 0 <= snd <= 2:
                        raise ValueError
                except (TypeError, ValueError):
                    errors.append(f'Scene {sid}: "sound" is a level from 0 (none) to 1 (full).')
                    snd = None
            sc["sound"] = snd
            sc["clip"] = str(s.get("clip") or "").strip()
            if sc["clip"] and not resolve_path(movie, sc["clip"]).is_file():
                warns.append(f'Scene {sid}: can\'t find the clip "{sc["clip"]}". Check the path: until then '
                             "the scene shows as not filmed.")
        elif typ == "card" and not sc["text"]:
            errors.append(f'Scene {sid}: a card needs "text", like "THIS SUMMER".')
        scenes.append(sc)
    if changed and fix_ids:
        write_json(path, raw)  # new scenes get their id written in, so every message matches the file
    total = timeline(scenes)
    t["scene_count"] = len(scenes)
    return t, scenes, errors, warns, total


def timeline(scenes):
    t = 0.0
    for sc in scenes:
        n = max(1, int(round(sc["seconds"] * FPS)))
        sc["frames"], sc["dur"], sc["start"] = n, n / FPS, t
        t += n / FPS
    return t


def vo_wps(G):
    """How fast this genre's narrator talks, in words a second (the free draft voice is made to match)."""
    try:
        return max(1.8, min(3.2, float(G.get("say", {}).get("rate", WPS * 60)) / 60))
    except (TypeError, ValueError, AttributeError):
        return WPS


def vo_room(s, vos, scenes, by, total):
    """Where a voiceover line starts, and what it has to stop before: the next line, a spoken line,
    the quiet moment, the title or the end."""
    st = s["start"] + s["vo_at"]
    ends = [(total, "the end")]
    i = vos.index(s)
    if i + 1 < len(vos):
        ends.append((vos[i + 1]["start"] + vos[i + 1]["vo_at"], "the next line"))
    for x in scenes:
        if x["start"] <= st + 0.05:
            continue
        if x["hush"]:
            ends.append((x["start"], f"the quiet moment in scene {x['id']}"))
        if x["type"] == "shot" and x["line"]:
            who = by[x["speaker"]]["first"] + "'s" if x.get("speaker") in by else "the"
            ends.append((x["start"] + 0.15, f"{who} line in scene {x['id']}"))
        if x["type"] == "title":
            ends.append((x["start"] + 0.3, "the title"))
    return st, min(ends, key=lambda e: e[0])


def review(t, scenes, cast, total):
    """Things worth fixing before anything gets made."""
    w = []
    by = {c["id"]: c for c in cast}
    shots = [s for s in scenes if s["type"] == "shot"]
    if total < 15:
        w.append(f"It's {total:.0f} seconds: short for a trailer. Most are 45 to 90.")
    elif total > 150:
        w.append(f"It's {mmss(total)}: long. Most trailers are 45 to 90 seconds, and 30 to 60 for social.")
    n_title = sum(1 for s in scenes if s["type"] == "title")
    if n_title == 0:
        w.append('There\'s no title card. Add {"type": "title"} near the end.')
    elif n_title > 1:
        w.append("There's more than one title card.")
    for c in cast:
        n = sum(1 for s in shots if c["id"] in s["people"])
        if n == 0:
            w.append(f"{c['name']} isn't in any shot.")
        elif c["star"] and n < 2:
            w.append(f"{c['name']} is the star but is in only one shot.")
    wps = vo_wps(genres().get(t["genre"], {}))
    vos = [s for s in scenes if s["vo"]]
    for s in vos:
        st, (end, what) = vo_room(s, vos, scenes, by, total)
        room = end - st - 0.2
        est = words(s["vo"]) / wps + 0.3
        if est > room:
            w.append(f"Scene {s['id']}: the voiceover takes about {est:.1f} s but there's {max(room, 0):.1f} s "
                     f"before {what}. Cut it to about {max(1, min(12, int(room * wps)))} words, or give the scene more time.")
        if words(s["vo"]) > 14:
            w.append(f"Scene {s['id']}: the voiceover is {words(s['vo'])} words. Trailer lines hit hardest at "
                     "about 4 to 12: split it over two scenes.")
    for s in shots:
        if len(s["people"]) > 4:
            w.append(f"Scene {s['id']}: {len(s['people'])} people. Faces in groups over 4 come out less exact: "
                     "make it a wide shot, or split it.")
        if s["line"]:
            est = words(s["line"]) / 2.8 + 0.5
            if est > s["dur"]:
                w.append(f"Scene {s['id']}: the line takes about {est:.1f} s but the shot is {s['dur']:.1f} s.")
            if not s["speaker"]:
                w.append(f"Scene {s['id']}: who says the line? Add them to the shot, or a \"speaker\".")
            if s["vo"]:
                w.append(f"Scene {s['id']}: a voiceover and a line in the same shot talk over each other.")
        if s["seconds"] > 8:
            w.append(f"Scene {s['id']}: {s['seconds']:g} s is long for a trailer shot (most are 1.5 to 4).")
        if s["from"] + s["seconds"] > CLIP_MAX:
            w.append(f"Scene {s['id']}: starts {s['from']:g} s in and runs {s['seconds']:g} s, past the "
                     f"{CLIP_MAX} s a clip is made at.")
    for s in scenes:
        if s["type"] == "card" and (len(s["text"]) > 40 or words(s["text"]) > 6):
            w.append(f"Scene {s['id']}: cards land best at 2 to 5 words. \"{s['text']}\" is long.")
    if shots and not any(s["people"] for s in shots) and cast:
        w.append("Nobody from the cast is in any shot.")
    return w


def music_plan(t, scenes, total, G):
    drop = next((s["start"] for s in scenes if s["beat"] == "drop"), None)
    if drop is None:
        first = next((i for i, s in enumerate(scenes) if s["type"] == "shot"), None)
        if first is not None:
            drop = next((s["start"] for s in scenes[first + 1:] if s["type"] == "card"), None)
    if drop is None:
        drop = total * 0.3
    hush = [(s["start"], s["start"] + s["dur"]) for s in scenes if s["hush"]]
    title_t = next((s["start"] for s in scenes if s["type"] == "title"), None)
    length = int(math.ceil(total + 1))
    p = [f"Instrumental movie trailer music, {length} seconds long: {G['music']}.",
         f"0:00 to {mmss_f(drop)}: quiet and tense, building slowly.",
         f"At {mmss_f(drop)}: a big hit, and the beat drops in."]
    at = drop
    for a, b in hush:
        if a > at:
            p.append(f"{mmss_f(at)} to {mmss_f(a)}: driving and building.")
            p.append(f"At {mmss_f(a)}: everything cuts out to near silence for about {max(1, round(b - a))} seconds.")
            at = b
    if title_t is not None and title_t >= at - 0.05:
        if title_t - at > 0.5:
            p.append(f"{mmss_f(at)} to {mmss_f(title_t)}: driving and building to the biggest moment.")
        p.append(f"At {mmss_f(title_t)}: one huge final hit for the title.")
    p.append(f"Then a short tail that ends cleanly at {mmss(length)}. No vocals, no lyrics.")
    return {"seconds": length, "drop": round(drop, 2), "hush": [[round(a, 2), round(b, 2)] for a, b in hush],
            "title": round(title_t, 2) if title_t is not None else None, "brief": " ".join(p)}


def load_all(args, need_scenes=True):
    movie = resolve_movie(args)
    cast = load_cast(movie)
    t, scenes, errors, warns, total = load_trailer(movie, cast)
    if errors:
        for e in errors:
            out("FIX", e)
        die("Fix trailer.json and run it again.")
    if need_scenes and not scenes:
        die("trailer.json has no scenes yet.")
    return movie, t, scenes, cast, total, genres()[t["genre"]], warns


def style_fonts(movie, t, G):
    kinds = {"title": G["fonts"]["title"], "card": G["fonts"]["card"], "text": G["fonts"]["text"],
             "light": "light", "sans": "sans", "narrow": "narrow"}
    res = {}
    for role, kind in kinds.items():
        p = t["fonts"].get(role)
        if p:
            pp = resolve_path(movie, p)
            if pp.is_file() and pp.suffix.lower() in (".ttf", ".otf"):
                res[role] = pp
                continue
            out("NOTE", f'The {role} font "{p}" isn\'t a .ttf or .otf file here, so the usual one is used.')
        res[role] = find_font(kind)
    return res


def shot_clip(movie, sc):
    if sc.get("clip"):
        p = resolve_path(movie, sc["clip"])
        return p if p.is_file() else None
    return newest(movie / "scenes", f"scene-{sc['id']:02d}", VIDEO_EXT)


def shot_still(movie, sc):
    return newest(movie / "stills", f"scene-{sc['id']:02d}", STILL_EXT)


def music_file(movie, t):
    if t["music"]:
        p = resolve_path(movie, t["music"])
        return p if p.is_file() else None
    return newest(movie / "sound", "music", AUDIO_EXT)


def poster_art(movie, t=None):
    """The picture behind the poster: the one poster --art last used, or the newest poster-art.png."""
    if t and t.get("poster_art"):
        p = resolve_path(movie, t["poster_art"])
        if p.is_file():
            return p
    return newest(movie, "poster-art", STILL_EXT)


def card_sub(p):
    """The small line under a name card: 'as "RUSH HOUR"' when the character is the person's name with a
    nickname in it, so the name isn't said twice; otherwise the whole character, or the role."""
    ch = p["character"]
    if not ch:
        return p["role"]
    m = re.search(r'["“”]([^"“”]+)["“”]', ch)
    if m and p["first"].lower() in ch.lower():
        return f'as "{m.group(1).strip()}"'
    return f"as {ch}"


# ---------------------------------------------------------------- pages

PAGE_CSS = """
*{box-sizing:border-box}
body{margin:0;background:#0b0b0d;color:#eee;font:16px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
header{padding:44px 24px 18px;text-align:center}
.kicker{letter-spacing:.32em;font-size:12px;color:var(--a);text-transform:uppercase}
h1{font-family:Impact,"Arial Narrow Bold","Helvetica Neue",sans-serif;font-weight:400;font-size:clamp(40px,8vw,84px);
letter-spacing:.02em;margin:8px 0 0;text-transform:uppercase;line-height:1}
.tag{color:#b8b8b8;font-style:italic;margin-top:10px}
.meta{color:#8a8a8a;font-size:13px;margin-top:10px}
footer{color:#777;text-align:center;font-size:13px;padding:18px 24px 48px;max-width:900px;margin:0 auto}
"""


def write_cast_page(movie, t, cast, G):
    accent = t.get("accent") or G["accent"]
    cards = []
    for c in cast:
        ph = cast_photos(movie, c)
        img = f'<img src="{html.escape(rel(movie, ph[0]))}" alt="">' if ph else '<div class="noimg">no photo yet</div>'
        cards.append(
            '<article class="card">' + img + '<div class="info">'
            + ('<span class="star">STARRING</span>' if c["star"] else "")
            + f'<div class="name">{html.escape(c["name"])}</div>'
            + (f'<div class="as">{html.escape(card_sub(c))}</div>' if c["character"] else "")
            + (f'<div class="role">{html.escape(c["role"])}</div>' if c["role"] else "")
            + (f'<div class="why">{html.escape(c["why"])}</div>' if c["why"] else "")
            + (f'<div class="line">&ldquo;{html.escape(c["line"])}&rdquo;</div>' if c["line"] else "")
            + "</div></article>")
    css = PAGE_CSS + """
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:22px;padding:18px 24px;max-width:1200px;margin:0 auto}
.card{background:#16161b;border-radius:14px;overflow:hidden;box-shadow:0 10px 30px rgba(0,0,0,.45)}
.card img,.noimg{width:100%;aspect-ratio:3/4;object-fit:cover;display:block;background:#222}
.noimg{display:flex;align-items:center;justify-content:center;color:#666}
.info{padding:14px 16px 18px}
.name{font-family:Impact,"Arial Narrow Bold",sans-serif;font-size:27px;text-transform:uppercase;letter-spacing:.03em;line-height:1.1}
.as{color:var(--a);font-weight:700;text-transform:uppercase;font-size:13px;letter-spacing:.1em;margin-top:4px}
.role{color:#bdbdbd;font-size:13px;margin-top:6px}
.why{color:#e2e2e2;font-size:14px;margin-top:10px;border-left:3px solid var(--a);padding-left:10px}
.line{color:#fff;font-style:italic;margin-top:10px}
.star{display:inline-block;background:var(--a);color:#111;font-weight:800;font-size:10px;letter-spacing:.16em;padding:2px 8px;border-radius:99px;margin-bottom:8px}
"""
    title = t["title"] or "Untitled"
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>The cast of {html.escape(title)}</title>
<style>:root{{--a:{html.escape(accent)}}}{css}</style></head><body>
<header><div class="kicker">{html.escape(G['name'])} &middot; the cast</div><h1>{html.escape(title)}</h1>
{f'<div class="tag">{html.escape(t["tagline"])}</div>' if t.get("tagline") else ""}</header>
<main class="grid">{''.join(cards)}</main>
<footer>Cast by Claude from what you said about each of them, never from their looks. Made with AI.</footer>
</body></html>"""
    (movie / "cast.html").write_text(page, encoding="utf-8")
    return movie / "cast.html"


def write_storyboard(movie, t, scenes, cast, total, G, mplan):
    accent = t.get("accent") or G["accent"]
    by = {c["id"]: c for c in cast}
    rows = []
    for s in scenes:
        if s["type"] == "shot":
            clip, still = shot_clip(movie, s), shot_still(movie, s)
            poster = f' poster="{html.escape(rel(movie, still))}"' if still else ""
            if clip:
                at = s.get("from", 0) + min(0.5, s["dur"] / 2)  # the browser shows this frame before it plays
                media = (f'<video src="{html.escape(rel(movie, clip))}#t={at:.2f}"{poster} controls muted playsinline '
                         'preload="metadata"></video>')
            elif still:
                media = f'<img src="{html.escape(rel(movie, still))}" alt="">'
            else:
                media = f'<div class="ph">scene {s["id"]}<br><small>not made yet</small></div>'
            who = ", ".join(by[p]["first"] for p in s["people"]) or "no cast"
            body = (f'<div class="type">Shot &middot; scene {s["id"]} &middot; {html.escape(who)}</div>'
                    f'<div class="act">{html.escape(s["action"])}</div>')
            bits = [x for x in (s["place"], s["camera"]) if x]
            if bits:
                body += f'<div class="sm">{html.escape(" · ".join(bits))}</div>'
            if s["name_card"]:
                p = by[s["name_card"]]
                body += (f'<div class="sm">Name card: {html.escape(p["name"].upper())} / '
                         f'{html.escape(card_sub(p).upper())}</div>')
            if s["line"]:
                sp = by[s["speaker"]]["first"] if s["speaker"] else "?"
                body += f'<div class="line">{html.escape(sp)}: &ldquo;{html.escape(s["line"])}&rdquo;</div>'
        else:
            label = {"logo": studio_name(t, cast) + " presents", "card": s["text"], "title": s["text"] or t["title"],
                     "end": s["text"] or t["release"] or G["release"]}[s["type"]]
            if s["type"] == "card" and s["sub"]:
                label += " / " + s["sub"]
            media = f'<div class="cardbox">{html.escape(label.upper())}</div>'
            kind = {"logo": "Studio logo", "card": "Card", "title": "Title card", "end": "End card"}[s["type"]]
            body = f'<div class="type">{kind} &middot; scene {s["id"]}</div>'
            if s["type"] == "title" and t["tagline"]:
                body += f'<div class="sm">{html.escape(t["tagline"])}</div>'
        if s["vo"]:
            body += f'<div class="vo">VOICEOVER: &ldquo;{html.escape(s["vo"])}&rdquo;</div>'
        if s["hush"]:
            body += '<div class="sm">The music drops out here.</div>'
        if s["beat"] == "drop":
            body += '<div class="sm">The beat drops here.</div>'
        rows.append(f'<div class="row"><div class="tc">{mmss(s["start"])}<small>{s["dur"]:.1f} s</small></div>'
                    f'<div class="media">{media}</div><div class="txt">{body}</div></div>')
    chips = "".join(f'<span class="chip">{html.escape(c["name"])}'
                    + (f' <i>as {html.escape(c["character"])}</i>' if c["character"] else "") + "</span>" for c in cast)
    ratio = "16/9" if t["format"] == "16:9" else "9/16"
    width = "300px" if t["format"] == "16:9" else "150px"
    css = PAGE_CSS + f"""
.chips{{margin-top:14px}}
.chip{{display:inline-block;background:#1d1d24;border:1px solid #2c2c36;border-radius:99px;padding:4px 12px;margin:3px;font-size:13px}}
.chip i{{color:var(--a);font-style:normal}}
main{{max-width:1080px;margin:0 auto;padding:8px 18px}}
.row{{display:grid;grid-template-columns:64px {width} 1fr;gap:18px;align-items:start;padding:14px 0;border-bottom:1px solid #1f1f26}}
.tc{{font-variant-numeric:tabular-nums;color:var(--a);font-weight:700}}
.tc small{{display:block;color:#777;font-weight:400}}
.media video,.media img,.ph,.cardbox{{width:100%;aspect-ratio:{ratio};object-fit:cover;border-radius:8px;background:#000;display:block}}
.ph{{display:flex;flex-direction:column;align-items:center;justify-content:center;color:#666;background:#15151a;border:1px dashed #333}}
.cardbox{{display:flex;align-items:center;justify-content:center;text-align:center;padding:10px;font-family:Impact,"Arial Narrow Bold",sans-serif;font-size:22px;letter-spacing:.04em;color:#fff;border:1px solid #222}}
.type{{color:#8d8d8d;font-size:12px;text-transform:uppercase;letter-spacing:.12em}}
.act{{font-size:17px;margin-top:4px}}
.sm{{color:#a9a9a9;font-size:13px;margin-top:4px}}
.vo{{margin-top:8px;color:#fff;font-style:italic}}
.line{{margin-top:8px;color:var(--a)}}
@media(max-width:640px){{.row{{grid-template-columns:52px 1fr}}.txt{{grid-column:1/3}}}}
"""
    title = t["title"] or "Untitled"
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}: the trailer, scene by scene</title>
<style>:root{{--a:{html.escape(accent)}}}{css}</style></head><body>
<header><div class="kicker">{html.escape(G['name'])} &middot; the trailer, scene by scene</div><h1>{html.escape(title)}</h1>
{f'<div class="tag">{html.escape(t["tagline"])}</div>' if t["tagline"] else ""}
<div class="meta">{mmss(total)} &middot; {len(scenes)} scenes &middot; {t['format']}</div>
<div class="chips">{chips}</div></header>
<main>{''.join(rows)}</main>
<footer><b>The music:</b> {html.escape(mplan['brief'])}<br><br>Written by Claude. Made with AI.</footer>
</body></html>"""
    (movie / "storyboard.html").write_text(page, encoding="utf-8")
    return movie / "storyboard.html"


# ---------------------------------------------------------------- commands: setup

def cmd_doctor(args):
    feats = ff_features()
    ready = True
    if not feats:
        out("FFMPEG", "missing. " + NO_FFMPEG)
        ready = False
    else:
        out("FFMPEG", f"{feats['version']} at {feats['path']}")
        need = [("drawtext", "draws the titles and the poster"), ("sidechain", "lowers the music under the voice"),
                ("loudnorm", "evens out the volume"), ("x264", "makes the MP4"), ("aac", "makes the sound")]
        for k, what in need:
            if not feats[k]:
                out("MISSING", f"this ffmpeg has no {k}, which {what}. Homebrew's ffmpeg has it all.")
                ready = False
        if feats["major"] and feats["major"] < 5:
            out("OLD", f"ffmpeg {feats['version']} is old; 5 or newer is needed for the sound mix.")
            ready = False
    for kind in ("impact", "condensed", "serif", "sans", "light", "narrow"):
        p = find_font(kind, quiet=True)
        out("FONT", f"{kind}: {p}" if p else f"{kind}: none found")
        if not p:
            ready = False
    if shutil.which("say"):
        out("VOICE", "a free draft voice is here (the Mac's say)")
    else:
        out("VOICE", "no free draft voice here: record the lines, or make them with Higgsfield")
    out("PHOTOS", "iPhone HEIC photos convert by themselves" if shutil.which("sips") else
        "send photos as JPG or PNG (this computer can't read HEIC)")
    out("MOVIES", str(studio_home()))
    out("READY" if ready else "NOT READY", "everything's here" if ready else "fix the lines above first")


def cmd_new(args):
    title = " ".join(args.title).strip()
    if not title:
        die('Give the movie a title: studio.py new "Last Call"')
    G = genres()
    genre = (args.genre or "action").lower()
    fmt = args.format or "16:9"
    if genre not in G:
        die(f'"{genre}" isn\'t one of the genres. Pick one of: {", ".join(G)}.')
    if fmt not in SIZES:
        die('The format is "16:9" (YouTube, a TV) or "9:16" (phones: Reels, TikTok, Shorts).')
    folder = Path(args.folder).expanduser().resolve() if args.folder else studio_home() / slugify(title)
    existed = (folder / "trailer.json").exists()
    for sub in ("photos", "stills", "scenes", "sound"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    if existed:
        raw = read_json(folder / "trailer.json")
        raw = raw if isinstance(raw, dict) else {}
        have_g = str(raw.get("genre") or "action").lower()
        have_f = str(raw.get("format") or "16:9")
        name = str(raw.get("title") or title)
        out("OPENED", f"{name} ({G[have_g]['name'] if have_g in G else have_g}, {have_f})")
        if args.genre and genre != have_g:
            out("NOTE", f'It\'s already {have_g}. To change it, set "genre" in trailer.json.')
        if args.format and fmt != have_f:
            out("NOTE", f'It\'s already {have_f}. To change it, set "format" in trailer.json.')
    else:
        write_json(folder / "trailer.json", {"title": title, "tagline": "", "genre": genre, "format": fmt,
                                             "scenes": []})
        out("NEW", f"{title} ({G[genre]['name']}, {fmt}"
            + (", for YouTube or a TV" if fmt == "16:9" else ", for phones") + ")")
    if not (folder / "cast.json").exists():
        write_json(folder / "cast.json", {"people": []})
    set_current(folder)
    out("FOLDER", str(folder))
    out("NEXT", "write cast.json (who's in it, with a photo each), then trailer.json (the scenes)")


def cmd_genres(args):
    G = genres()
    if args.name:
        g = G.get(args.name.lower())
        if not g:
            die(f'"{args.name}" isn\'t one of the genres. Pick one of: {", ".join(G)}.')
        out("GENRE", f"{args.name.lower()}: {g['name']}")
        out("LOOK", g["look"])
        out("CARDS", " / ".join(g["cards"]))
        out("ROLES", ", ".join(g["roles"]))
        out("MUSIC", g["music"])
        out("VOICE", g["vo"])
        out("SOUNDS", g["sfx"])
        return
    out("GENRES", f"{len(G)}")
    for k, g in G.items():
        print(f"  {k:<8} {g['name']}: {g['look'].split(',')[0]}. Roles: {', '.join(g['roles'][:5])}...")


def cmd_cast(args):
    movie = resolve_movie(args)
    cast = load_cast(movie, need=True)
    t = {"title": "", "tagline": "", "genre": "action", "accent": ""}
    if (movie / "trailer.json").exists():
        raw = read_json(movie / "trailer.json")
        if isinstance(raw, dict):
            t.update({k: str(raw.get(k) or t[k]) for k in t})
    G = genres().get(t["genre"].lower(), genres()["action"])
    problems = 0
    for c in cast:
        if not c["photos"]:
            out("NO PHOTO", f"{c['name']}: add a photo of their face to cast.json.")
            problems += 1
            continue
        if len(c["photos"]) > 3:
            out("NOTE", f"{c['name']}: only the first 3 photos are used.")
        made = []
        for k, src in enumerate(c["photos"][:3], 1):
            sp = resolve_path(movie, src)
            if not sp.is_file():
                die(f"Can't find {c['name']}'s photo: {src}")
            if sp.suffix.lower() not in PHOTO_EXT:
                die(f"{sp.name} isn't a photo this tool can read (JPG, PNG, HEIC or WebP).")
            dst = movie / "photos" / f"{c['id']}-{k}.jpg"
            convert_photo(sp, dst)
            made.append(dst)
        for k in range(len(made) + 1, 4):
            old = movie / "photos" / f"{c['id']}-{k}.jpg"
            if old.exists():
                old.unlink()
        sizes = [image_size(p) for p in made]
        small = [s for s in sizes if s and min(s) < 512]
        role = f" as {c['character']}" if c["character"] else ""
        role += f" ({c['role']})" if c["role"] else ""
        dims = ", ".join(f"{s[0]}x{s[1]}" for s in sizes if s)
        pid = f" (id {c['id']})" if c["id"] != ascii_id(c["first"]) else ""
        out("STAR" if c["star"] else "CAST", f"{c['name']}{pid}{role}: {len(made)} photo{'s' if len(made) > 1 else ''} {dims}")
        if small:
            out("SMALL", f"{c['name']}: a photo is under 512 pixels. A bigger, sharper one keeps the face truer.")
        if not c["character"] and not c["role"]:
            out("NO ROLE", f"{c['name']} has no character or role yet.")
    page = write_cast_page(movie, t, cast, G)
    out("PHOTOS", str(movie / "photos"))
    out("CAST SHEET", str(page))
    out("OPEN IT", page.as_uri())
    if problems:
        out("NEXT", "add the missing photos to cast.json and run cast again")
    else:
        out("NEXT", "look at every photo in photos/: one clear face, in good light, no sunglasses. "
            "Then write trailer.json and run script")


# ---------------------------------------------------------------- commands: the script and the shots

def cmd_script(args):
    movie, t, scenes, cast, total, G, warns = load_all(args)
    by = {c["id"]: c for c in cast}
    out("TRAILER", f"{t['title']} ({G['name']}, {t['format']}, {mmss(total)}, {len(scenes)} scenes)")
    if t["tagline"]:
        out("TAGLINE", t["tagline"])
    print()
    for s in scenes:
        head = f"  {mmss(s['start']):>5}  {s['type'].upper():<5} #{s['id']:<3}"
        if s["type"] == "shot":
            who = ", ".join(by[p]["first"] for p in s["people"]) or "no cast"
            print(f"{head} {s['dur']:.1f} s  [{who}] {s['action']}")
            if s["name_card"]:
                p = by[s["name_card"]]
                print(f"{'':22}NAME CARD {p['name'].upper()} / {card_sub(p).upper()}")
            if s["line"]:
                sp = by[s["speaker"]]["first"] if s["speaker"] else "?"
                print(f"{'':22}{sp.upper()}: \"{s['line']}\"")
        else:
            label = {"logo": studio_name(t, cast) + " presents", "card": s["text"] + (f" / {s['sub']}" if s["sub"] else ""),
                     "title": (s["text"] or t["title"]) + (f" / {s['sub'] or t['tagline']}" if (s["sub"] or t["tagline"]) else ""),
                     "end": s["text"] or t["release"] or G["release"]}[s["type"]]
            print(f"{head} {s['dur']:.1f} s  {label.upper() if s['type'] != 'title' else label}")
        if s["vo"]:
            print(f"{'':22}VOICEOVER \"{s['vo']}\"")
        if s["hush"]:
            print(f"{'':22}(the music drops out)")
    print()
    mp = music_plan(t, scenes, total, G)
    out("MUSIC", f"a {mp['seconds']} s track (a second longer than the trailer, to fade out). The beat drops at "
        f"{mmss_f(mp['drop'])}" + (f", the big hit at {mmss_f(mp['title'])}" if mp["title"] is not None else "") + ".")
    page = write_storyboard(movie, t, scenes, cast, total, G, mp)
    out("STORYBOARD", str(page))
    out("OPEN IT", page.as_uri())
    all_w = warns + review(t, scenes, cast, total)
    for w in all_w:
        out("WARN", w)
    if not all_w:
        out("LOOKS GOOD", "nothing to fix")
    out("NEXT", "film it: shots (the prompts for every shot), then the stills and clips with Higgsfield, or film "
        "the scenes yourself (filming.md). cut makes a preview at any point")


def ref_words(idx, word):
    if len(idx) == 1:
        return f"reference {word} {idx[0]}"
    return f"reference {word}s {', '.join(map(str, idx[:-1]))} and {idx[-1]}"


def star_text(p, idx, word):
    s = f"{p['first']} (the person in {ref_words(idx, word)})" if idx else p["first"]
    if p["character"]:
        s += f" as {p['character']}"
    elif p["role"]:
        s += f" as {p['role'][0].lower() + p['role'][1:]}"
    if p["costume"]:
        s += f", wearing {p['costume']}"
    return s


def build_plan(movie, t, scenes, cast, total, G, no_stills=False):
    by = {c["id"]: c for c in cast}
    photos = {c["id"]: [rel(movie, p) for p in cast_photos(movie, c)] for c in cast}
    missing = [c["name"] for c in cast if not photos[c["id"]]]
    fmt = t["format"]
    aspect_words = "wide 16:9" if fmt == "16:9" else "tall 9:16 vertical"
    look = G["look"] + (f", {t['look']}" if t["look"] else "")
    plan = {"movie": t["title"], "folder": str(movie), "format": fmt, "resolution": t["resolution"],
            "photos": photos, "stills": [], "clips": [], "voice": [], "lines_to_record": []}
    for s in scenes:
        if s["type"] != "shot":
            continue
        people = [by[p] for p in s["people"]]
        per = 1 if len(people) > 3 else (2 if len(people) > 1 else 3)
        refs, labels = [], []
        for p in people:
            ph = photos[p["id"]][:per]
            labels.append((p, list(range(len(refs) + 1, len(refs) + len(ph) + 1))))
            refs += ph
        stars = "; ".join(star_text(p, idx, "photo") for p, idx in labels)
        sp = [f"A cinematic film still from {a_kind(G)} movie trailer, {aspect_words} frame.",
              sentence(s["action"])]
        if s["place"]:
            sp.append(f"Setting: {sentence(s['place'])}")
        if s["camera"]:
            sp.append(f"Camera: {sentence(s['camera'])}")
        if people:
            sp.append(f"Starring {stars}.")
            sp.append("Each face matches its reference photos exactly: the same face, hair, skin tone and age.")
        sp.append(f"Look: {look}.")
        sp.append("Photorealistic, like a frame from a big-budget movie. No text, no captions, no logos, no watermarks.")
        line_file = newest(movie / "sound", f"line-{s['id']:02d}", AUDIO_EXT)
        speaker = by.get(s["speaker"]) if s["speaker"] else None
        talk = bool(s["line"]) and not line_file
        vp = [sentence(s["action"])]
        if s["camera"]:
            vp.append(f"Camera: {sentence(s['camera'])}")
        if s["place"]:
            vp.append(f"Setting: {sentence(s['place'])}")
        use_still = not no_stills
        if people:
            if use_still:
                names = "; ".join(f"{p['first']}" + (f" as {p['character']}" if p["character"] else "") for p in people)
                vp.append(f"Start from the first frame exactly, and keep everyone in it looking exactly like their "
                          f"reference images ({names}).")
            else:
                vp.append(f"Starring {'; '.join(star_text(p, idx, 'image') for p, idx in labels)}. "
                          "Each face matches its reference images exactly.")
        elif use_still:
            vp.append("Start from the first frame exactly.")
        vp.append(f"Look: {look}. Smooth, cinematic motion with real-world physics.")
        if talk and speaker:
            vp.append(f'{speaker["first"]} says, clearly: "{s["line"]}"')
        elif people:
            vp.append("Nobody speaks.")
        vp.append(f"Sound: {s['sfx'] or 'realistic sound effects for what happens on screen'}. No music. "
                  "No on-screen text or subtitles.")
        gen = max(CLIP_MIN, min(CLIP_MAX, int(math.ceil(s["from"] + s["seconds"] + 0.3))))
        tag = f"scene-{s['id']:02d}"
        if use_still:
            plan["stills"].append({
                "scene": s["id"], "save_as": f"stills/{tag}.png", "refs": refs,
                "params": {"model": "auto", "use_case": "film_story", "aspect_ratio": fmt,
                           "prompt": " ".join(sp)}})
        mode = "omni_reference" if (use_still or refs) else "t2v"
        plan["clips"].append({
            "scene": s["id"], "save_as": f"scenes/{tag}.mp4", "seconds_used": s["seconds"], "from": s["from"],
            "start_image": f"stills/{tag}.png" if use_still else None, "refs": refs,
            "talks": talk, "params": {"model": "seedance_2_5", "mode": mode, "duration": gen, "resolution": t["resolution"],
                                      "aspect_ratio": fmt, "generate_audio": True, "prompt": " ".join(vp)}})
        if s["line"] and speaker:
            plan["lines_to_record"].append({"scene": s["id"], "who": speaker["name"], "line": s["line"],
                                            "save_as": f"sound/line-{s['id']:02d}.m4a"})
    for s in scenes:
        if s["vo"]:
            plan["voice"].append({"scene": s["id"], "text": s["vo"], "save_as": f"sound/vo-{s['id']:02d}.mp3",
                                  "params": {"model": "seed_audio", "prompt": s["vo"], "voice_type": "preset",
                                             "voice_id": "PICK ONE WITH list_voices", "speech_rate": -10,
                                             "pitch_rate": -2, "format": "mp3"}})
    mp = music_plan(t, scenes, total, G)
    plan["music"] = {"save_as": "sound/music.mp3", "plan": mp,
                     "params": {"model": "elevenlabs_music_v2_5", "prompt": mp["brief"], "duration": mp["seconds"],
                                "force_instrumental": True}}
    posted = cast[:6]
    pp_refs, pp_labels = [], []
    for p in posted:
        ph = photos[p["id"]][:1]
        pp_labels.append((p, list(range(len(pp_refs) + 1, len(pp_refs) + len(ph) + 1))))
        pp_refs += ph
    scene_desc = t["poster"] or (
        "the whole cast together, heroic and confident, looking toward the camera, with the movie's world behind them"
        if len(posted) > 1 else "the star, heroic and confident, three-quarter view, with the movie's world behind them")
    poster_prompt = (f"Key art for {a_kind(G)} movie poster, tall 2:3 frame. {cap(sentence(scene_desc))} "
                     + (f"Starring {'; '.join(star_text(p, idx, 'photo') for p, idx in pp_labels)}. "
                        "Each face matches its reference photos exactly. " if posted else "")
                     + f"Look: {look}. Keep the top fifth and the bottom third darker and simpler, with no faces "
                       "there, for the title and credits. Photorealistic. No text, no letters, no logos, no watermarks.")
    plan["poster"] = {"save_as": "poster-art.png", "refs": pp_refs,
                      "params": {"model": "auto", "use_case": "ads_social", "aspect_ratio": "2:3",
                                 "prompt": poster_prompt}}
    secs = sum(c["params"]["duration"] for c in plan["clips"])
    plan["totals"] = {"stills": len(plan["stills"]), "clips": len(plan["clips"]), "clip_seconds": secs,
                      "voice_lines": len(plan["voice"]), "music_seconds": mp["seconds"]}
    return plan, missing


def cmd_shots(args):
    movie, t, scenes, cast, total, G, warns = load_all(args)
    plan, missing = build_plan(movie, t, scenes, cast, total, G, no_stills=args.no_stills)
    if missing:
        die(f"No photos copied yet for {', '.join(missing)}: run cast first.")
    write_json(movie / "shots.json", plan)
    for c in plan["clips"]:
        st = next((x for x in plan["stills"] if x["scene"] == c["scene"]), None)
        refs = len(c["refs"])
        out(f"SHOT {c['scene']}", f"{c['params']['duration']} s clip ({c['seconds_used']:g} s used)"
            + (", a still first" if st else "") + (f", {refs} photo{'s' if refs != 1 else ''}" if refs else ", no cast")
            + (", talks" if c["talks"] else ""))
    tt = plan["totals"]
    out("TO MAKE", f"{tt['stills']} stills, {tt['clips']} clips ({tt['clip_seconds']} s of video at {t['resolution']}, "
        f"{t['format']}), {tt['voice_lines']} voice lines, {tt['music_seconds']} s of music, the poster art")
    out("PROMPTS", str(movie / "shots.json"))
    out("NEXT", "price it (estimate the stills, clips, voice and music), ask, then make "
        + ("the stills first" if plan["stills"] else "the clips"))


# ---------------------------------------------------------------- commands: check

def contact_sheet(movie, items, fmt, dest, font):
    if not items:
        return None
    work = fresh_work(movie, ".studio-sheet")
    ink = Ink(work)
    tw, th = (384, 216) if fmt == "16:9" else (216, 384)
    for i, (label, src, at) in enumerate(items, 1):
        pre = ["-ss", f"{at:.2f}"] if at is not None else []
        vf = (f"scale={tw}:{th}:force_original_aspect_ratio=increase,crop={tw}:{th},setsar=1,"
              + ink.draw(label, font, 20, "white", 8, 8, box=True))
        run_ff(pre + ["-i", str(src), "-frames:v", "1", "-vf", vf, f"c-{i:03d}.png"], f"grab a frame of {label}", cwd=work)
    cols = min(len(items), 4 if fmt == "16:9" else 6)
    rows = int(math.ceil(len(items) / cols))
    run_ff(["-i", "c-%03d.png", "-vf", f"tile={cols}x{rows}:padding=6:margin=6:color=0x111111", "-frames:v", "1",
            "-q:v", "3", str(dest)], "make the contact sheet", cwd=work)
    shutil.rmtree(work, ignore_errors=True)
    return dest


def cmd_check(args):
    movie, t, scenes, cast, total, G, warns = load_all(args)
    W, H = SIZES[t["format"]]
    want = W / H
    shots = [s for s in scenes if s["type"] == "shot"]
    by = {c["id"]: c for c in cast}
    stills = clips = 0
    items, missing_clip, missing_still = [], [], []
    for w in warns:
        out("WARN", w)
    for s in shots:
        clip, still = shot_clip(movie, s), shot_still(movie, s)
        stills += bool(still)
        if not clip:
            missing_clip.append(s["id"])
            if still:
                items.append((f"{s['id']} still", still, None))
            else:
                missing_still.append(s["id"])
            continue
        clips += 1
        info = probe(clip)
        need = s["from"] + s["dur"]
        notes = []
        if not info["video"]:
            out(f"SCENE {s['id']}", f"{clip.name} has no picture in it.")
            continue
        if info["duration"] + 0.05 < need:
            notes.append(f"it's {info['duration']:.1f} s but needs {need:.1f} s (from {s['from']:g} s + {s['dur']:.1f} s): "
                         f"the last {need - info['duration']:.1f} s freeze")
        if info["height"] and abs(info["width"] / info["height"] - want) > 0.08:
            notes.append(f"it's {info['width']}x{info['height']}, not {t['format']}: it gets cropped to fit")
        if s["line"] and not newest(movie / "sound", f"line-{s['id']:02d}", AUDIO_EXT) and not info["audio"]:
            notes.append("it has no sound, so the line isn't heard: make it with sound, or record the line")
        used = (f", using {s['from']:.1f} to {min(need, info['duration']):.1f} s of it" if s["from"] > 0 else "")
        out(f"SCENE {s['id']}", f"{clip.name}: {info['duration']:.1f} s, {info['width']}x{info['height']}"
            + (", sound" if info["audio"] else ", no sound") + used + ("" if notes else ": fine"))
        for n in notes:
            out("", n)
        items.append((str(s["id"]), clip, min(max(0.0, info["duration"] - 0.1), s["from"] + s["dur"] / 2)))
    out("STILLS", f"{stills} made" + (f". Not filmed and no still yet: scene {', '.join(map(str, missing_still))}"
                                     if missing_still and stills else "")
        + (" (a scene filmed another way needs none)" if not stills else ""))
    out("CLIPS", f"{clips} of {len(shots)}" + (f". Missing: scene {', '.join(map(str, missing_clip))}" if missing_clip else ""))
    vos = [s for s in scenes if s["vo"]]
    have = 0
    for s in vos:
        f = newest(movie / "sound", f"vo-{s['id']:02d}", AUDIO_EXT)
        if not f:
            continue
        have += 1
        lead, last = speech_span(f)
        d = last - lead
        st, (end, what) = vo_room(s, vos, scenes, by, total)
        if st + d > end + 0.05:
            out("VOICE", f"{f.name} talks for {d:.1f} s and runs {st + d - end:.1f} s into {what}. "
                "Make it shorter or faster, or give the scene more time.")
    gone = [f"vo-{s['id']:02d}" for s in vos if not newest(movie / "sound", f"vo-{s['id']:02d}", AUDIO_EXT)]
    out("VOICE", f"{have} of {len(vos)} lines" + (f". Missing: {', '.join(gone)}" if gone else ""))
    m = music_file(movie, t)
    if m:
        md = probe(m)["duration"] - t["music_from"]
        out("MUSIC", f"{m.name}, {md:.0f} s" + ("" if md + 0.5 >= total else
            f": the trailer is {total:.0f} s, so the music ends at {mmss(md)}"))
    else:
        out("MUSIC", "none yet (sound/music.mp3)")
    art = poster_art(movie, t)
    out("POSTER ART", art.name if art else "none yet (poster-art.png), or use a frame: poster --frame N")
    sheet = contact_sheet(movie, items, t["format"], movie / "contact.jpg", find_font("sans")) if items else None
    write_storyboard(movie, t, scenes, cast, total, G, music_plan(t, scenes, total, G))
    if sheet:
        out("CONTACT", f"{sheet}  (every scene made so far in one picture: look at it)"
            + (f". Not in it yet: scene {', '.join(map(str, missing_still))}" if missing_still else ""))
    if missing_clip:
        out("NEXT", "film the missing scenes, or cut a preview now (the missing ones use their still or a card). "
            "To finish without a scene, take it out of trailer.json")
    elif have < len(vos) or not m:
        out("NEXT", "the voice and the music, then cut")
    else:
        out("NEXT", "cut")


# ---------------------------------------------------------------- commands: voice

def say_voices():
    r = subprocess.run(["say", "-v", "?"], capture_output=True, text=True, errors="replace")
    names = []
    for line in r.stdout.splitlines():
        m = re.match(r"^(.+?)\s+([a-z]{2}_[A-Z]{2})\s+#", line)
        if m:
            names.append((m.group(1).strip(), m.group(2)))
    return names


def cmd_voice(args):
    movie, t, scenes, cast, total, G, warns = load_all(args)
    vos = [s for s in scenes if s["vo"]]
    if not vos:
        die('No voiceover in trailer.json yet: add "vo" to the scenes that have narration.')
    if not args.say:
        for s in vos:
            f = newest(movie / "sound", f"vo-{s['id']:02d}", AUDIO_EXT)
            out(f"VO {s['id']:02d}", f"{'HAVE ' + f.name if f else 'missing'}  \"{s['vo']}\"")
        out("NEXT", "make them with Higgsfield, record them (sound/vo-03.m4a), or run voice --say for a free draft")
        return
    if not shutil.which("say"):
        die("The free draft voice needs a Mac. Record the lines yourself, or make them with Higgsfield.")
    have = say_voices()
    names = [n for n, _ in have]
    want = args.voice or G["say"]["voice"]
    voice = next((n for n in [want, "Daniel", "Alex", "Fred", "Ralph"] if n in names), None)
    if not voice:
        voice = next((n for n, loc in have if loc.startswith("en_")), names[0] if names else None)
    if not voice:
        die("The Mac's say command has no voices installed.")
    if args.voice and voice != args.voice:
        out("NOTE", f'There\'s no voice "{args.voice}" on this Mac, so {voice} reads it.')
    rate = int(args.rate or G["say"]["rate"])
    pitch = float(G["say"]["pitch"])
    wps = max(1.5, min(4.0, rate / 60))
    by = {c["id"]: c for c in cast}
    work = fresh_work(movie)
    (movie / "sound").mkdir(exist_ok=True)
    made = 0
    for s in vos:
        old = newest(movie / "sound", f"vo-{s['id']:02d}", AUDIO_EXT)
        if old and not args.redo:
            out("KEPT", f"{old.name} (add --redo to replace it)")
            continue
        txt = work / f"vo-{s['id']:02d}.txt"
        txt.write_text(s["vo"], encoding="utf-8")
        aiff = work / f"vo-{s['id']:02d}.aiff"
        r = subprocess.run(["say", "-v", voice, "-r", str(rate), "-o", str(aiff), "-f", str(txt)],
                           capture_output=True, text=True)
        if r.returncode != 0 or not aiff.exists():
            die(f"The Mac couldn't read line {s['id']} aloud: {r.stderr.strip()[:200]}")
        dst = movie / "sound" / f"vo-{s['id']:02d}.wav"
        # The Mac reads fast whatever rate it's given, so the line is slowed to trailer pace here:
        # deeper (asetrate), then stretched to the genre's words a second (atempo keeps the new pitch).
        said = probe(aiff)["duration"] or 1.0
        target = words(s["vo"]) / wps + 0.15
        tempo = max(0.6, min(1.1, said / target))
        af = (f"aresample=44100,asetrate={int(44100 * pitch)},aresample=44100,atempo={tempo / pitch:.4f},"
              "highpass=f=60,aecho=0.8:0.5:40:0.15,alimiter=limit=0.9:level=0")
        run_ff(["-i", str(aiff), "-af", af, "-ac", "2", str(dst)], f"make line {s['id']} deeper")
        lead, last = speech_span(dst)
        d = last - lead
        out(f"VO {s['id']:02d}", f"{dst.name}, {d:.1f} s  \"{s['vo']}\"")
        st, (end, what) = vo_room(s, vos, scenes, by, total)
        if st + d > end + 0.05:
            out("TOO LONG", f"it runs {st + d - end:.1f} s into {what}: shorten the line, or give the scene more time")
        made += 1
    shutil.rmtree(work, ignore_errors=True)
    out("VOICE", f"{made} line{'s' if made != 1 else ''} in {voice}'s voice, made deeper. It's a free draft: "
        "a Higgsfield voice or your own recording sounds far more like a real trailer.")
    out("NEXT", "check, then cut")


# ---------------------------------------------------------------- commands: the cut

def render_frames(work, dest, W, H, frames, draws=(), blocks=(), post=(), bg="black"):
    """A card: text on a background, plus blocks of text drawn small and stretched tall (billing)."""
    dur = frames / FPS + 0.5
    args = ["-f", "lavfi", "-i", f"color=c={bg}:s={W}x{H}:r={FPS}:d={dur:.3f}"]
    fc = [f"[0:v]{','.join(draws) if draws else 'null'}[b0]"]
    last = "b0"
    for k, (bw, bh, stretch, bdraws, y) in enumerate(blocks, 1):
        args += ["-f", "lavfi", "-i", f"color=c=black@0.0:s={bw}x{bh}:r={FPS}:d={dur:.3f},format=rgba"]
        fc.append(f"[{k}:v]{','.join(bdraws)},scale={bw}:{int(bh * stretch)}[k{k}]")
        fc.append(f"[{last}][k{k}]overlay=x=(W-w)/2:y={int(y)}[b{k}]")
        last = f"b{k}"
    fc.append(f"[{last}]{','.join(post) if post else 'null'},format=yuv420p[v]")
    run_ff(args + ["-filter_complex", ";".join(fc), "-map", "[v]", "-frames:v", str(frames)] + ENC + [dest.name],
           f"draw {dest.stem}", cwd=work)


def music_credit(t):
    """Who the credits say made the music: "music_by" when it's set ("" leaves the credit out), nobody for
    your own track (the "music" key), and AI for music made for the trailer."""
    if t.get("music_by_set"):
        return t["music_by"].upper() or None
    if t.get("music"):
        return None
    return "AI"


def billing_groups(t, cast, G):
    """The credits, each one a group that stays on one line. The cast's names can wrap between names."""
    studio = studio_name(t, cast).upper()
    names = [c["name"].upper() for c in cast] or ["YOU"]
    director = (t["director"] or (cast[0]["name"] if cast else "YOU")).upper()
    groups = [[f"{studio} PRESENTS"], [f"{a_kind(G).upper()} PICTURE"], [f"STARRING {names[0]}"] + names[1:],
              [f"\"{t['title'].upper()}\""], ["CASTING BY CLAUDE"], ["WRITTEN BY CLAUDE"]]
    who = music_credit(t)
    if who:
        groups.append([f"MUSIC BY {who}"])
    groups.append([f"DIRECTED BY {director}"])
    return groups


def billing_lines(font, groups, size, max_w, max_lines=4):
    """The credits block as the fewest lines that fit, balanced so no credit splits ("CASTING BY / CLAUDE")
    and no name sits alone on a line."""
    atoms, seps = [], []
    for g in groups:
        for k, a in enumerate(g):
            if atoms:
                seps.append("   " if k else "     ")
            atoms.append(a)
    n = len(atoms)
    if not n:
        return []

    def text(i, j):
        s = atoms[i]
        for k in range(i + 1, j):
            s += seps[k - 1] + atoms[k]
        return s

    cache = {}

    def width(i, j):
        if (i, j) not in cache:
            cache[(i, j)] = ttf(font).width(text(i, j), size)
        return cache[(i, j)]

    inf = float("inf")
    most = min(max_lines, n)
    for lines in range(1, most + 1):
        best = [[inf] * (lines + 1) for _ in range(n + 1)]  # best[j][l]: the longest line, atoms[:j] on l lines
        cut = [[0] * (lines + 1) for _ in range(n + 1)]
        best[0][0] = 0
        for l in range(1, lines + 1):
            for j in range(l, n + 1):
                for i in range(l - 1, j):
                    if best[i][l - 1] < inf:
                        v = max(best[i][l - 1], width(i, j))
                        if v < best[j][l]:
                            best[j][l], cut[j][l] = v, i
        if best[n][lines] <= max_w or lines == most:
            res, j = [], n
            for l in range(lines, 0, -1):
                i = cut[j][l]
                res.append(text(i, j))
                j = i
            return res[::-1]
    return [text(0, n)]


def cmd_cut(args):
    movie, t, scenes, cast, total, G, warns = load_all(args)
    for w in warns:
        out("WARN", w)
    W, H = SIZES[t["format"]]
    base = min(W, H)
    fonts = style_fonts(movie, t, G)
    accent = col(t["accent"] or G["accent"])
    white = col(G.get("color", "#FFFFFF"))
    by = {c["id"]: c for c in cast}
    bars = t["bars"] and t["format"] == "16:9"
    barh = int((H - W / 2.39) / 2) if bars else 0
    work = fresh_work(movie)
    ink = Ink(work)
    segs, notes, preview = [], [], []
    for i, s in enumerate(scenes):
        seg = work / f"s{i + 1:03d}.mp4"
        segs.append(seg.name)
        prev_card = i > 0 and scenes[i - 1]["type"] != "shot"
        next_card = i + 1 < len(scenes) and scenes[i + 1]["type"] != "shot"
        dur, frames = s["dur"], s["frames"]
        if s["type"] == "shot":
            over = []
            if bars:
                over += [f"drawbox=x=0:y=0:w=iw:h={barh}:color=black:t=fill",
                         f"drawbox=x=0:y=ih-{barh}:w=iw:h={barh}:color=black:t=fill"]
            if s["name_card"]:
                p = by[s["name_card"]]
                n1 = p["name"].upper()
                sub = card_sub(p).upper()
                s1 = fit(fonts["card"], [n1], W * 0.8, int(base * 0.068))
                s2 = fit(fonts["text"], [sub], W * 0.8, int(base * 0.036)) if sub else 0
                x = int(base * 0.07)
                y2 = H - barh - int(base * 0.085) - s2
                y1 = y2 - int(s1 * 1.08)
                a = "if(lt(t,0.3),0,if(lt(t,0.7),(t-0.3)/0.4,1))"
                over.append(ink.draw(n1, fonts["card"], s1, white, x, y1, alpha=a, shadow=3))
                if sub:
                    over.append(ink.draw(sub, fonts["text"], s2, accent, x + 2, y2, alpha=a, shadow=2))
            fades = []
            if prev_card:
                fades.append("fade=t=in:st=0:d=0.25")
            if next_card:
                fades.append(f"fade=t=out:st={max(0.0, dur - 0.3):.3f}:d=0.3")
            clip, still = shot_clip(movie, s), shot_still(movie, s)
            cover = [f"scale={W}:{H}:force_original_aspect_ratio=increase", f"crop={W}:{H}", "setsar=1"]
            if clip:
                info = probe(clip)
                start = s["from"]
                if info["duration"] and start >= info["duration"] - 0.2:
                    notes.append(f"Scene {s['id']}: the clip is only {info['duration']:.1f} s, so it starts at 0.")
                    start = 0.0
                avail = (info["duration"] or dur) - start
                vf = cover + [f"fps={FPS}"]
                if avail < dur - 0.02:
                    vf.append(f"tpad=stop_mode=clone:stop_duration={dur - avail + 0.5:.2f}")
                    notes.append(f"Scene {s['id']}: the clip runs out {dur - avail:.1f} s early, so its last frame holds.")
                run_ff(["-ss", f"{start:.3f}", "-i", str(clip), "-vf", ",".join(vf + over + fades), "-an",
                        "-frames:v", str(frames)] + ENC + [seg.name], f"cut scene {s['id']}", cwd=work)
            elif still:
                zoom = f"scale=w='trunc({W}*(1+0.06*t/{dur:.3f})/2)*2':h=-2:eval=frame"
                vf = cover + [zoom, f"crop={W}:{H}", "setsar=1"]
                run_ff(["-loop", "1", "-framerate", str(FPS), "-i", str(still), "-vf", ",".join(vf + over + fades),
                        "-frames:v", str(frames)] + ENC + [seg.name], f"cut scene {s['id']} from its still", cwd=work)
                preview.append(f"{s['id']} (a still for now)")
            else:
                sz = int(base * 0.04)
                lines = wrap(fonts["light"], s["action"], sz, W * 0.78)[:4]
                d = [ink.draw(f"SCENE {s['id']}  ·  NOT FILMED YET", fonts["sans"], int(base * 0.026), col("#8A8A8A"),
                              "(w-text_w)/2", int(H * 0.32))]
                y = H * 0.42
                for ln in lines:
                    d.append(ink.draw(ln, fonts["light"], sz, col("#D8D8D8"), "(w-text_w)/2", int(y)))
                    y += sz * 1.35
                render_frames(work, seg, W, H, frames, draws=d + over, post=fades, bg="0x15171C")
                preview.append(str(s["id"]))
            continue
        fin = "fade=t=in:st=0:d=0.4"
        fout = f"fade=t=out:st={max(0.0, dur - 0.45):.3f}:d=0.45"
        if s["type"] == "logo":
            name = spaced(studio_name(t, cast).upper())
            s1 = fit(fonts["sans"], [name], W * 0.84, int(base * 0.042))
            s2 = int(base * 0.022)
            d = [ink.draw(name, fonts["sans"], s1, white, "(w-text_w)/2", int(H / 2 - s1 * 0.9)),
                 ink.draw(spaced("PRESENTS"), fonts["light"], s2, col("#BBBBBB"), "(w-text_w)/2", int(H / 2 + s1 * 0.6))]
            render_frames(work, seg, W, H, frames, draws=d, post=["fade=t=in:st=0:d=0.6",
                          f"fade=t=out:st={max(0.0, dur - 0.6):.3f}:d=0.6"])
        elif s["type"] == "card":
            txt = s["text"].upper()
            lines = [txt] if fit(fonts["card"], [txt], W * 0.86, base * 0.095) >= base * 0.06 else \
                wrap(fonts["card"], txt, base * 0.075, W * 0.86)
            s1 = fit(fonts["card"], lines, W * 0.86, int(base * 0.095))
            gap = s1 * 1.12
            top = H / 2 - (len(lines) * gap) / 2 - (base * 0.02 if s["sub"] else 0)
            d = [ink.draw(ln, fonts["card"], s1, white, "(w-text_w)/2", int(top + k * gap)) for k, ln in enumerate(lines)]
            if s["sub"]:
                s2 = fit(fonts["text"], [s["sub"].upper()], W * 0.8, int(base * 0.04))
                d.append(ink.draw(s["sub"].upper(), fonts["text"], s2, accent, "(w-text_w)/2",
                                  int(top + len(lines) * gap + base * 0.02)))
            render_frames(work, seg, W, H, frames, draws=d, post=[fin, fout])
        elif s["type"] == "title":
            title = (s["text"] or t["title"]).upper()
            lines, s1 = split_title(title, fonts["title"], W * 0.86, int(base * 0.17), 3 if H > W else 2)
            gap = s1 * 1.02
            tag = (s["sub"] or t["tagline"]).upper()
            s2 = fit(fonts["light"], [spaced(tag)], W * 0.86, int(base * 0.03)) if tag else 0
            block = len(lines) * gap + (s2 * 2.2 if tag else 0)
            top = H / 2 - block / 2
            d = [ink.draw(ln, fonts["title"], s1, white, "(w-text_w)/2", int(top + k * gap)) for k, ln in enumerate(lines)]
            if tag:
                d.append(ink.draw(spaced(tag), fonts["light"], s2, accent, "(w-text_w)/2", int(top + len(lines) * gap + s2 * 0.9)))
            zoom = [f"scale=w='trunc({W}*(1+0.045*t/{dur:.3f})/2)*2':h=-2:eval=frame", f"crop={W}:{H}"]
            render_frames(work, seg, W, H, frames, draws=d, post=zoom + ["fade=t=in:st=0:d=0.5",
                          f"fade=t=out:st={max(0.0, dur - 0.6):.3f}:d=0.6"])
        else:  # end
            title = t["title"].upper()
            lines, s1 = split_title(title, fonts["title"], W * 0.8, int(base * 0.1), 3 if H > W else 2)
            rel_txt = (s["text"] or t["release"] or G["release"]).upper()
            s2 = fit(fonts["card"], [rel_txt], W * 0.8, int(base * 0.06))
            tall = H > W
            bsize = int(base * (0.025 if tall else 0.019))
            bw = W * (0.88 if tall else 0.8)
            blines = billing_lines(fonts["narrow"], billing_groups(t, cast, G), bsize, bw, 5 if tall else 4)
            bsize = fit(fonts["narrow"], blines, bw, bsize)
            bh = int(len(blines) * bsize * 1.25 + 6)
            block = len(lines) * s1 * 1.02 + base * 0.03 + s2 + base * 0.07 + bh * 2.3
            y = max(H * 0.1, (H * 0.88 - block) / 2)  # the whole block in the middle, above MADE WITH AI
            d = []
            for ln in lines:
                d.append(ink.draw(ln, fonts["title"], s1, white, "(w-text_w)/2", int(y)))
                y += s1 * 1.02
            y += base * 0.03
            d.append(ink.draw(rel_txt, fonts["card"], s2, accent, "(w-text_w)/2", int(y)))
            y += s2 + base * 0.07
            bd = [ink.draw(ln, fonts["narrow"], bsize, col("#E6E6E6"), "(w-text_w)/2", int(3 + k * bsize * 1.25))
                  for k, ln in enumerate(blines)]
            made = spaced("MADE WITH AI")
            s3 = int(base * 0.02)
            d.append(ink.draw(made, fonts["light"], s3, col("#FFFFFF", 0.7), "(w-text_w)/2", int(H * 0.9)))
            render_frames(work, seg, W, H, frames, draws=d, blocks=[(W, bh, 2.3, bd, y)],
                          post=[fin, f"fade=t=out:st={max(0.0, dur - 0.6):.3f}:d=0.6"])
    (work / "list.txt").write_text("".join(f"file '{n}'\n" for n in segs), encoding="utf-8")
    run_ff(["-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", "video.mp4"], "join the scenes", cwd=work)
    sound = mix_sound(movie, t, scenes, total, work)
    name = "trailer-preview.mp4" if preview else "trailer.mp4"
    dest = movie / name
    run_ff(["-i", str(work / "video.mp4"), "-i", str(work / "sound.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", "-movflags", "+faststart", str(dest)], "put it together")
    if not preview and (movie / "trailer-preview.mp4").exists():
        (movie / "trailer-preview.mp4").unlink()
    info = probe(dest)
    for n in notes:
        out("NOTE", n)
    out("SOUND", sound)
    if preview:
        out("PREVIEW", f"not filmed yet: scene {', '.join(preview)}. This is a moving storyboard to check the "
            "timing. Film those scenes (or use your own footage), or take them out of trailer.json, and cut again: "
            "then it saves trailer.mp4.")
    out("TRAILER", f"{dest}  ({mmss(info['duration'])}, {info['width']}x{info['height']})")
    items = []
    for s in scenes:
        at = s["start"] + s["dur"] * (0.5 if s["type"] == "shot" else 0.6)
        items.append((f"{mmss(s['start'])} #{s['id']}", dest, min(at, max(0.0, info["duration"] - 0.05))))
    sheet = contact_sheet(movie, items, t["format"], movie / "trailer-frames.jpg", find_font("sans"))
    shutil.rmtree(work, ignore_errors=True)
    out("FRAMES", f"{sheet}  (a frame from every scene of the cut: look at it before you show it)")
    out("OPEN IT", dest.as_uri())


VOICE_LUFS, FX_LUFS, MUSIC_LUFS, MASTER_LUFS = -16.0, -20.0, -17.0, -14.0


def mix_sound(movie, t, scenes, total, work):
    """Every sound at the right level: each one is measured and set to a standard loudness first, the music
    drops under the voice, and the whole mix is brought to streaming loudness (-14 LUFS) without clipping."""
    events = []
    for s in scenes:
        vo = newest(movie / "sound", f"vo-{s['id']:02d}", AUDIO_EXT)
        if vo:
            events.append(dict(voice_event(vo), at=s["start"] + s["vo_at"], what="vo"))
        if s["type"] != "shot":
            continue
        line = newest(movie / "sound", f"line-{s['id']:02d}", AUDIO_EXT)
        if line:
            events.append(dict(voice_event(line), at=s["start"] + 0.15, what="line"))
        clip = shot_clip(movie, s)
        if clip and probe(clip)["audio"]:
            talk = bool(s["line"]) and not line
            lvl = s["sound"] if s["sound"] is not None else (1.0 if talk else t["scene_sound"])
            if lvl > 0:
                info = probe(clip)
                start = s["from"] if s["from"] < info["duration"] - 0.2 else 0.0
                events.append({"path": clip, "at": s["start"], "vol": lvl, "kind": "voice" if talk else "fx",
                               "what": "talk" if talk else "fx",
                               "ss": start, "dur": min(s["dur"], max(0.1, info["duration"] - start))})
    music = music_file(movie, t)
    args, fc, voice, fx = [], [], [], []
    for k, e in enumerate(events):
        if "ss" in e:
            args += ["-ss", f"{e['ss']:.3f}", "-t", f"{e['dur']:.3f}"]
        args += ["-i", str(e["path"])]
        target = VOICE_LUFS if e["kind"] == "voice" else FX_LUFS
        gain = level_to(e["path"], target, e.get("ss"), e.get("dur")) + 20 * math.log10(e["vol"])
        ms = int(round(e["at"] * 1000))
        ch = f"[{k}:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume={gain:.2f}dB"
        if "ss" in e:
            ch += f",afade=t=in:d=0.04,afade=t=out:st={max(0.0, e['dur'] - 0.06):.3f}:d=0.06"
        ch += f",adelay={ms}|{ms}[e{k}]"
        fc.append(ch)
        (voice if e["kind"] == "voice" else fx).append(f"[e{k}]")

    def mixdown(labels, name):
        if len(labels) == 1:
            fc.append(f"{labels[0]}anull[{name}]")
        else:
            fc.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0:dropout_transition=0[{name}]")

    def count(what, one, many):
        n = sum(1 for e in events if e["what"] == what)
        return [f"{n} {one if n == 1 else many}"] if n else []

    parts, desc = [], []
    desc += count("vo", "voiceover line", "voiceover lines") + count("line", "recorded line", "recorded lines")
    desc += count("talk", "line spoken in its scene", "lines spoken in their scenes")
    if any(abs(s["vo_at"] - VO_AT) > 0.01 for s in scenes if s["vo"]):
        desc.append("voiceover start times set by hand")
    if voice:
        mixdown(voice, "vox0")
    if fx:
        mixdown(fx, "fx")
        by_hand = any(s.get("sound") is not None for s in scenes if s["type"] == "shot")
        desc.append(f"{len(fx)} scene sound{'s' if len(fx) != 1 else ''} at {round(t['scene_sound'] * 100)}%"
                    + (" (some set per scene)" if by_hand else ""))
    if music:
        mi = len(events)
        args += ["-i", str(music)]
        mlen = probe(music)["duration"] - t["music_from"]
        end = min(total, max(0.5, mlen))
        mgain = level_to(music, MUSIC_LUFS) + 20 * math.log10(max(t["music_volume"], 0.001))
        ch = (f"[{mi}:a]atrim=start={t['music_from']:.3f},asetpts=PTS-STARTPTS,"
              f"aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume={mgain:.2f}dB")
        for s in scenes:
            if s["hush"]:
                ch += f",volume=enable='between(t,{s['start']:.3f},{s['start'] + s['dur']:.3f})':volume=0.08"
        ch += f",afade=t=in:d=0.3,afade=t=out:st={max(0.0, end - 2.5):.3f}:d=2.5,apad=whole_dur={total:.3f}[mus]"
        fc.append(ch)
        if voice:
            fc.append(f"[vox0]apad=whole_dur={total:.3f},asplit=2[vox][key]")
            fc.append("[mus][key]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=400:makeup=1[musd]")
            parts += ["[vox]", "[musd]"]
        else:
            parts.append("[mus]")
        desc.append(f"music ({music.name}" + (f" from {mmss_f(t['music_from'])}" if t["music_from"] else "")
                    + (f", at {round(t['music_volume'] * 100)}%" if abs(t["music_volume"] - 1) > 0.001 else "")
                    + (", lowered under the voice" if voice else "") + ")")
    elif voice:
        parts.append("[vox0]")
    if fx:
        parts.append("[fx]")
    if not parts:
        run_ff(["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{total:.3f}", str(work / "sound.wav")],
               "make the silent sound track")
        return "none yet: no voice, music or scene sound, so the trailer is silent"
    mixdown(parts, "mix")
    fc.append(f"[mix]apad=whole_dur={total:.3f},atrim=0:{total:.3f}[aout]")
    raw = work / "sound-raw.wav"
    run_ff(args + ["-filter_complex", ";".join(fc), "-map", "[aout]", "-ac", "2", "-c:a", "pcm_f32le", str(raw)],
           "mix the sound")
    have = loudness(raw)
    gain = max(-20.0, min(20.0, MASTER_LUFS - have)) if have is not None else 0.0
    run_ff(["-i", str(raw), "-af", f"volume={gain:.2f}dB,alimiter=limit=0.79:attack=4:release=60:level=0:latency=1",
            "-c:a", "pcm_s16le", str(work / "sound.wav")], "even out the volume")
    final = loudness(work / "sound.wav")
    return ", ".join(desc) + (f"; loudness {final:.1f} LUFS (streaming apps play at -14)" if final is not None else "")


# ---------------------------------------------------------------- commands: the poster

def cmd_poster(args):
    movie, t, scenes, cast, total, G, warns = load_all(args, need_scenes=False)
    W, H = 1800, 2700
    work = fresh_work(movie)
    ink = Ink(work)
    fonts = style_fonts(movie, t, G)
    accent = col(t["accent"] or G["accent"])
    if args.art and args.frame:
        die("Use --art or --frame, not both.")
    if args.frame:
        m = re.fullmatch(r"(\d+)(?:@(\d+(?:\.\d+)?))?", args.frame.strip())
        if not m:
            die("--frame is a scene number, and a second if you like: --frame 4 or --frame 4@1.5")
        sc = next((s for s in scenes if s["id"] == int(m.group(1)) and s["type"] == "shot"), None)
        if not sc:
            die(f"There's no shot with the id {m.group(1)}.")
        clip = shot_clip(movie, sc)
        src = clip or shot_still(movie, sc)
        if not src:
            die(f"Scene {sc['id']} isn't filmed yet, and has no still.")
        at = float(m.group(2)) if m.group(2) else (sc["from"] + sc["dur"] / 2 if clip else None)
        art = work / "frame.png"
        run_ff((["-ss", f"{at:.2f}"] if at is not None else []) + ["-i", str(src), "-frames:v", "1", str(art)],
               "grab the frame")
        if t["format"] == "16:9":
            out("NOTE", "A wide frame loses its sides on a tall poster. Poster art made for it (2:3) looks better.")
    else:
        art = resolve_path(movie, args.art) if args.art else poster_art(movie, t)
        if args.art and not Path(art).is_file():
            die(f"Can't find the picture {args.art}.")
        if not art or not Path(art).is_file():
            die("There's no poster art yet. Make it (shots.json has the prompt, saved as poster-art.png), "
                "or take a frame from a scene: poster --frame 4")
        if args.art:
            keep = rel(movie, Path(art).resolve())
            raw = read_json(movie / "trailer.json")
            if isinstance(raw, dict) and raw.get("poster_art") != keep:
                raw["poster_art"] = keep
                write_json(movie / "trailer.json", raw)
                out("SAVED", f'"poster_art" in trailer.json, so next time plain poster uses this picture')
    size = any_image_size(art)
    if size and abs(size[0] / size[1] - W / H) > 0.06 and not args.frame:
        out("NOTE", f"The art is {size[0]}x{size[1]}, not 2:3, so it's cropped to fit.")
    if size:
        used_h = size[1] if size[0] / size[1] > W / H else size[0] * H / W
        blow = H / max(1, used_h)
        if blow > 1.6:
            out("NOTE", f"The picture is {size[0]}x{size[1]}, so the poster blows it up {blow:.1f}x: fine on a phone, "
                "soft printed big. For a print, use art at least 1200x1800.")
    names = [c["name"].upper() for c in cast[:8]]
    d = []
    y = H * 0.045
    if names:
        nline = "      ".join(names)
        ns = fit(fonts["sans"], [nline], W * 0.9, 64)
        if ns < 40 and len(names) > 3:
            half = (len(names) + 1) // 2
            nl = ["      ".join(names[:half]), "      ".join(names[half:])]
            ns = fit(fonts["sans"], nl, W * 0.9, 64)
        else:
            nl = [nline]
        for ln in nl:
            d.append(ink.draw(ln, fonts["sans"], ns, "white", "(w-text_w)/2", int(y), shadow=2))
            y += ns * 1.35
    if t["tagline"]:
        tg = t["tagline"].upper()
        ts = fit(fonts["light"], [spaced(tg)], W * 0.86, 44)
        y += ns * 0.5 if names else 0
        d.append(ink.draw(spaced(tg), fonts["light"], ts, col("#FFFFFF", 0.92), "(w-text_w)/2", int(y), shadow=2))
    lines, s1 = split_title(t["title"].upper(), fonts["title"], W * 0.88, 330, 3)
    gap = s1 * 1.0
    top = H * 0.735 - (len(lines) * gap) / 2
    for k, ln in enumerate(lines):
        d.append(ink.draw(ln, fonts["title"], s1, "white", "(w-text_w)/2", int(top + k * gap), shadow=4))
    yb = top + len(lines) * gap + H * 0.018
    rel_txt = (t["release"] or G["release"]).upper()
    rs = fit(fonts["card"], [rel_txt], W * 0.8, 74)
    d.append(ink.draw(rel_txt, fonts["card"], rs, accent, "(w-text_w)/2", int(yb), shadow=2))
    bsize = 27
    blines = billing_lines(fonts["narrow"], billing_groups(t, cast, G), bsize, W * 0.8, 4)
    bsize = fit(fonts["narrow"], blines, W * 0.8, bsize)
    bh = int(len(blines) * bsize * 1.22 + 6)
    bd = [ink.draw(ln, fonts["narrow"], bsize, col("#E8E8E8"), "(w-text_w)/2", int(3 + k * bsize * 1.22))
          for k, ln in enumerate(blines)]
    by0 = H * 0.952 - bh * 2.3
    d.append(ink.draw(spaced("MADE WITH AI"), fonts["light"], 26, col("#FFFFFF", 0.75), "(w-text_w)/2", int(H * 0.962)))
    gtop, gbot = int(H * 0.30), int(H * 0.52)
    fc = [f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,format=rgba[art]",
          f"[1:v]format=rgba[g1]", f"[2:v]format=rgba[g2]",
          "[art][g1]overlay=0:0[a1]", f"[a1][g2]overlay=0:{H - gbot}[a2]",
          f"[a2]{','.join(d)}[a3]",
          f"[3:v]{','.join(bd)},scale={W}:{int(bh * 2.3)}[bb]",
          f"[a3][bb]overlay=0:{int(by0)},format=yuv420p[v]"]
    args_ = ["-i", str(Path(art).resolve()),
             "-f", "lavfi", "-i", f"gradients=s={W}x{gtop}:c0=black@0.88:c1=black@0.0:x0=0:y0=0:x1=0:y1={gtop}:nb_colors=2",
             "-f", "lavfi", "-i", f"gradients=s={W}x{gbot}:c0=black@0.0:c1=black@0.94:x0=0:y0=0:x1=0:y1={gbot}:nb_colors=2",
             "-f", "lavfi", "-i", f"color=c=black@0.0:s={W}x{bh},format=rgba",
             "-filter_complex", ";".join(fc), "-map", "[v]", "-frames:v", "1", "-q:v", "2", str(movie / "poster.jpg")]
    run_ff(args_, "make the poster", cwd=work)
    shutil.rmtree(work, ignore_errors=True)
    out("POSTER", f"{movie / 'poster.jpg'}  ({W}x{H}, 2:3)")
    out("OPEN IT", (movie / "poster.jpg").as_uri())
    out("NEXT", "look at it: every name spelled right, the title clear of faces, nothing important cut off")


# ---------------------------------------------------------------- commands: status

def cmd_status(args):
    movie = resolve_movie(args, must=False)
    if not movie:
        out("MOVIE", 'none yet. Start one: studio.py new "Your Title" --genre action')
        out("MOVIES", str(studio_home()))
        return
    cast = load_cast(movie)
    out("FOLDER", str(movie))
    if not (movie / "trailer.json").exists():
        out("NEXT", "write trailer.json")
        return
    t, scenes, errors, warns, total = load_trailer(movie, cast)
    if errors:
        out("TRAILER", f"trailer.json has {len(errors)} thing{'s' if len(errors) != 1 else ''} to fix: run script")
        return
    G = genres()[t["genre"]]
    shots = [s for s in scenes if s["type"] == "shot"]
    filmed = sum(1 for s in shots if shot_clip(movie, s))
    stills = sum(1 for s in shots if shot_still(movie, s))
    vos = [s for s in scenes if s["vo"]]
    voiced = sum(1 for s in vos if newest(movie / "sound", f"vo-{s['id']:02d}", AUDIO_EXT))
    out("MOVIE", f"{t['title']} ({G['name']}, {t['format']}, {mmss(total)}, {len(scenes)} scenes)")
    out("CAST", ", ".join(f"{c['name']}" + (f" as {c['character']}" if c["character"] else "") for c in cast) or "nobody yet")
    out("FILMED", f"{filmed} of {len(shots)} shots" + (f" ({stills} stills made)" if stills else ""))
    out("VOICE", f"{voiced} of {len(vos)} lines")
    out("MUSIC", music_file(movie, t).name if music_file(movie, t) else "none yet")
    for f in ("trailer.mp4", "trailer-preview.mp4", "poster.jpg", "cast.html", "storyboard.html"):
        if (movie / f).exists():
            out("MADE", f)
    if not cast:
        nxt = "write cast.json, then run cast"
    elif not scenes:
        nxt = "write the scenes in trailer.json, then run script"
    elif filmed < len(shots):
        todo = [str(s["id"]) for s in shots if not shot_clip(movie, s)]
        nxt = (f"film scene {', '.join(todo)} (with Higgsfield: shots, then a still and a clip each; or your own "
               "footage), or take them out of trailer.json. cut makes a preview meanwhile")
    elif voiced < len(vos) or not music_file(movie, t):
        nxt = "the voice and the music"
    elif not (movie / "trailer.mp4").exists():
        nxt = "cut"
    elif not (movie / "poster.jpg").exists():
        nxt = "the poster"
    else:
        nxt = "it's done. Share it with the cast first"
    out("NEXT", nxt)


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(prog="studio.py", description="The Movie Studio tool.")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--movie", help="the movie folder (default: the one you're on)")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("doctor", parents=[common], help="what this computer has")
    p = sub.add_parser("new", parents=[common], help="a folder for a new movie")
    p.add_argument("title", nargs="+")
    p.add_argument("--genre", help="action, heist, spy, sci-fi, horror, comedy, romcom or epic (default: action)")
    p.add_argument("--format", help='"16:9" for YouTube or a TV (the default), "9:16" for Reels, TikTok and Shorts')
    p.add_argument("--folder", help="make it here instead of the Movie Studio folder")
    p = sub.add_parser("genres", parents=[common], help="the genres")
    p.add_argument("name", nargs="?")
    sub.add_parser("cast", parents=[common], help="the cast sheet from cast.json")
    sub.add_parser("script", parents=[common], help="the trailer, scene by scene")
    p = sub.add_parser("shots", parents=[common], help="every shot's prompts and pictures")
    p.add_argument("--no-stills", action="store_true", help="film straight from the photos, with no still first")
    sub.add_parser("check", parents=[common], help="what's made and what's missing")
    p = sub.add_parser("voice", parents=[common], help="the voiceover lines")
    p.add_argument("--say", action="store_true", help="a free draft in the Mac's own voice")
    p.add_argument("--voice", help="which Mac voice (say -v '?' lists them)")
    p.add_argument("--rate", type=int, help="how fast the narrator talks, in words a minute (the genre sets it)")
    p.add_argument("--redo", action="store_true", help="replace lines you already have")
    sub.add_parser("cut", parents=[common], help="the trailer")
    p = sub.add_parser("poster", parents=[common], help="the movie poster")
    p.add_argument("--art", help="the picture to use (default: poster-art.png); remembered for next time")
    p.add_argument("--frame", help="a frame from a scene instead: 4, or 4@1.5 for 1.5 s in")
    sub.add_parser("status", parents=[common], help="the movie you're on")
    args = ap.parse_args()
    cmds = {"doctor": cmd_doctor, "new": cmd_new, "genres": cmd_genres, "cast": cmd_cast, "script": cmd_script,
            "shots": cmd_shots, "check": cmd_check, "voice": cmd_voice, "cut": cmd_cut, "poster": cmd_poster,
            "status": cmd_status}
    if not args.cmd:
        ap.print_help()
        return
    cmds[args.cmd](args)


if __name__ == "__main__":
    main()
