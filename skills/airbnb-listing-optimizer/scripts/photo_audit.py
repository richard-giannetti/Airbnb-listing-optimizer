#!/usr/bin/env python3
"""Measure a folder of listing photos and build numbered contact sheets to look at.

  python3 photo_audit.py PHOTOS_DIR --out audit            measure, contact sheets, audit.json
  python3 photo_audit.py PHOTOS_DIR --out audit --cover 7  also preview how photo 7 crops
  python3 photo_audit.py PHOTOS_DIR --out audit --prepare  also write upload-ready copies

Needs Pillow (pip install pillow). Originals are never changed. Numbers only find technical
problems: what a photo shows, and whether it sells the place, needs a pair of eyes.
"""
import argparse
import json
import re
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageStat
except ImportError:
    sys.exit("This tool needs Pillow: pip install pillow")

import knowledge  # noqa: E402

EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
UNREADABLE = {".heic", ".heif", ".dng", ".cr2", ".nef", ".arw", ".tif", ".tiff"}
MIN_W, MIN_H = knowledge.value("photo_min_width"), knowledge.value("photo_min_height")
GOOD_LONG_SIDE = 2000
CROPS = {"wide-3x2": (3, 2), "square-1x1": (1, 1), "tall-4x5": (4, 5)}


def natural(path):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", path.name)]


def dhash(img):
    """64-bit fingerprint: similar pictures get similar numbers."""
    px = list(img.convert("L").resize((9, 8), Image.Resampling.LANCZOS).tobytes())
    bits = 0
    for y in range(8):
        for x in range(8):
            bits = bits << 1 | (px[y * 9 + x] > px[y * 9 + x + 1])
    return bits


def measure(img):
    small = img.copy()
    small.thumbnail((1000, 1000))
    grey = small.convert("L")
    hist, total = grey.histogram(), grey.width * grey.height
    stat = ImageStat.Stat(grey)
    edges = grey.filter(ImageFilter.Kernel((3, 3), (0, 1, 0, 1, -4, 1, 0, 1, 0), scale=1, offset=128))
    edges = edges.crop((2, 2, edges.width - 2, edges.height - 2))
    r, _, b = ImageStat.Stat(small).mean
    return {
        "brightness": round(stat.mean[0]),
        "contrast": round(stat.stddev[0]),
        "sharpness": round(ImageStat.Stat(edges).var[0]),
        "blown_pct": round(100 * sum(hist[250:]) / total, 1),
        "black_pct": round(100 * sum(hist[:6]) / total, 1),
        "warmth": round(r - b),
    }


def problems(width, height, m, gps):
    """(severity, message). 'fix' = should not go live like this; 'check' = look at it."""
    out = []
    if max(width, height) < MIN_W or min(width, height) < MIN_H:
        out.append(("fix", f"{width}x{height} is under Airbnb's {MIN_W}x{MIN_H} minimum; use the original"))
    elif max(width, height) < GOOD_LONG_SIDE:
        out.append(("check", f"long side is {max(width, height)} px; look for a bigger original"))
    if height > width:
        out.append(("check", "portrait: fine as a detail, weak as one of the first five"))
    elif width / height > 2:
        out.append(("check", "very wide: the sides are likely to be cropped"))
    if m["brightness"] < 75:
        out.append(("fix", "dark: reshoot in daylight or lift the exposure (ignore for dusk shots)"))
    elif m["brightness"] > 205:
        out.append(("check", "very bright: may look washed out"))
    if m["blown_pct"] > 12:
        out.append(("check", f"{m['blown_pct']}% pure white: is the view through the window lost?"))
    if m["contrast"] < 32:
        out.append(("check", "flat: low contrast"))
    if m["sharpness"] < 40:
        out.append(("check", "soft: may be blurred, or just a plain scene; zoom in"))
    if m["warmth"] > 55:
        out.append(("check", "strong yellow/orange cast: lamps on, or white balance off"))
    elif m["warmth"] < -85:
        out.append(("check", "strong blue cast (normal for sky, sea and pools)"))
    if gps:
        out.append(("check", "file contains GPS coordinates: use --prepare before sharing it anywhere"))
    return out


def font(size):
    try:
        return ImageFont.load_default(size)
    except TypeError:  # old Pillow
        return ImageFont.load_default()


def contact_sheets(items, out, per_sheet=12, cols=3, cell=(480, 360)):
    made = []
    for start in range(0, len(items), per_sheet):
        chunk = items[start:start + per_sheet]
        rows = -(-len(chunk) // cols)
        sheet = Image.new("RGB", (cols * cell[0], rows * cell[1]), "white")
        draw = ImageDraw.Draw(sheet)
        for i, item in enumerate(chunk):
            x, y = i % cols * cell[0], i // cols * cell[1]
            with Image.open(item["path"]) as raw:
                thumb = ImageOps.exif_transpose(raw).convert("RGB")
            thumb.thumbnail((cell[0] - 12, cell[1] - 34))
            sheet.paste(thumb, (x + 6, y + 28))
            draw.text((x + 6, y + 4), f"{item['n']}  {item['file'][:38]}", fill="black", font=font(18))
        path = out / f"contact-sheet-{start // per_sheet + 1}.jpg"
        sheet.save(path, quality=85)
        made.append(path.name)
    return made


def crop_previews(item, out):
    with Image.open(item["path"]) as raw:
        img = ImageOps.exif_transpose(raw).convert("RGB")
    names = []
    for name, ratio in CROPS.items():
        view = ImageOps.fit(img, (ratio[0] * 200, ratio[1] * 200))
        names.append(f"cover-{item['n']}-{name}.jpg")
        view.save(out / names[-1], quality=88)
    return names


def prepare(items, out):
    """Upright, at most 4000 px, sRGB as is, no metadata. No retouching."""
    folder = out / "upload-ready"
    folder.mkdir(exist_ok=True)
    for item in items:
        with Image.open(item["path"]) as raw:
            icc = raw.info.get("icc_profile")
            img = ImageOps.exif_transpose(raw).convert("RGB")
        img.thumbnail((4000, 4000))
        clean = Image.new("RGB", img.size)
        clean.paste(img)
        clean.save(folder / f"{item['n']:02d}-{Path(item['file']).stem}.jpg", quality=92, icc_profile=icc)
    return folder.name


def audit(folder):
    items, skipped = [], []
    for path in sorted((p for p in Path(folder).iterdir() if p.is_file()), key=natural):
        if path.suffix.lower() in UNREADABLE:
            skipped.append(f"{path.name}: export it as JPEG first")
        if path.suffix.lower() not in EXTENSIONS:
            continue
        try:
            with Image.open(path) as raw:
                gps = bool(raw.getexif().get_ifd(0x8825))
                img = ImageOps.exif_transpose(raw).convert("RGB")
        except Exception as e:  # a broken file must not stop the audit
            skipped.append(f"{path.name}: can't be read ({type(e).__name__})")
            continue
        m = measure(img)
        items.append({"n": len(items) + 1, "file": path.name, "path": str(path), "width": img.width, "height": img.height,
                      **m, "problems": [{"severity": s, "message": t} for s, t in problems(img.width, img.height, m, gps)],
                      "_hash": dhash(img)})
    twins = [[a["n"], b["n"]] for i, a in enumerate(items) for b in items[i + 1:]
             if bin(a["_hash"] ^ b["_hash"]).count("1") <= 8]
    for item in items:
        del item["_hash"]
    return items, twins, skipped


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--out", default="photo-audit")
    ap.add_argument("--cover", type=int, action="append", default=[], metavar="N", help="preview crops of photo N (repeatable)")
    ap.add_argument("--prepare", action="store_true", help="write upright, metadata-free copies")
    args = ap.parse_args()
    if not Path(args.folder).is_dir():
        sys.exit(f"Not a folder: {args.folder}")
    items, twins, skipped = audit(args.folder)
    if not items:
        sys.exit("No readable JPEG, PNG or WebP photos found. " + "; ".join(skipped))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    result = {"photos": items, "near_duplicates": twins, "skipped": skipped, "contact_sheets": contact_sheets(items, out)}
    for n in args.cover:
        match = [i for i in items if i["n"] == n]
        if not match:
            sys.exit(f"There is no photo {n} (1-{len(items)})")
        result.setdefault("cover_previews", []).extend(crop_previews(match[0], out))
    if args.prepare:
        result["upload_ready"] = prepare(items, out)
    (out / "audit.json").write_text(json.dumps(result, indent=2, ensure_ascii=False))

    print(f"{len(items)} photos, {sum(i['width'] >= i['height'] for i in items)} landscape")
    for i in items:
        for p in i["problems"]:
            print(f"  {i['n']:>3} {i['file'][:34]:<34} {p['severity']:<5} {p['message']}")
    for a, b in twins:
        print(f"  {a} and {b} look nearly the same: keep the better one")
    for s in skipped:
        print(f"  skipped {s}")
    print(f"Now look at {', '.join(result['contact_sheets'])} in {out}/")


if __name__ == "__main__":
    main()
