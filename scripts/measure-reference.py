#!/usr/bin/env python3
"""Measure a downloaded reference reel so the rebuild copies numbers, not impressions.

Usage:
    python3 measure-reference.py REEL.mp4 [--at 8.0] [--band-top 300 --band-bottom 560]

Prints, for the frame sampled at --at:
  * the letterbox band: exact top/bottom rows of the video window, its height and centre
  * the header text block above the band: bbox, line count, line pitch, implied font size
  * the caption text inside the band: bbox and centre, for two or three sampled times

Everything is in pixels of the reference's own canvas. Feed those numbers straight into
the Palmier conversions in the skill; do not round them into "about 45" first.
"""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    sys.exit("pip install pillow")

CAP_RATIO = 0.717  # Helvetica/Arial cap height as a fraction of em


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,r_frame_rate",
         "-show_entries", "format=duration", "-of", "json", "--", path],
        capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    s = d["streams"][0]
    n, den = s["r_frame_rate"].split("/")
    return s["width"], s["height"], float(n) / float(den), float(d["format"]["duration"])


def grab(path, t, dest):
    subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", path,
                    "-frames:v", "1", "-y", dest], check=True)
    return Image.open(dest).convert("L")


def rows(im, lo, hi, thresh, mode):
    """Return the lit rows in [lo,hi). mode 'mean' finds the video band (broad,
    mid-brightness content); mode 'max' finds text (sparse, very bright)."""
    px, w = im.load(), im.size[0]
    out = []
    for y in range(lo, hi):
        vals = [px[x, y] for x in range(0, w, 2)]
        v = (sum(vals) / len(vals)) if mode == "mean" else max(vals)
        if v > thresh:
            out.append(y)
    return out


def spans(ys, min_height=1):
    """Group consecutive rows into [start, end] runs, merging gaps of up to 2px.

    min_height drops the stray 2-3px runs that thresholding carves out of a single
    text line (accent marks, the thin waist of a row of glyphs). Without it a
    3-line block reports as 2 or 5 runs and the line count is wrong.
    """
    if not ys:
        return []
    runs, s, p = [], ys[0], ys[0]
    for y in ys[1:]:
        if y - p > 2:
            runs.append((s, p))
            s = y
        p = y
    runs.append((s, p))
    return [r for r in runs if r[1] - r[0] + 1 >= min_height]


def bbox(im, lo, hi, thresh=200):
    px, w = im.load(), im.size[0]
    xs = [x for y in range(lo, hi) for x in range(w) if px[x, y] > thresh]
    ys = [y for y in range(lo, hi) for x in range(0, w, 2) if px[x, y] > thresh]
    return (min(xs), max(xs), min(ys), max(ys)) if xs else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("reel")
    ap.add_argument("--at", type=float, default=None, help="seconds to sample (default 40%% in)")
    ap.add_argument("--caption-at", type=float, nargs="*", default=None)
    args = ap.parse_args()

    w, h, fps, dur = probe(args.reel)
    at = args.at if args.at is not None else dur * 0.4
    print(f"canvas {w}x{h}  {fps:g}fps  {dur:.2f}s\n")

    tmp = Path(tempfile.mkdtemp())
    im = grab(args.reel, at, str(tmp / "f.png"))

    # 1. video band: broad mid-brightness content
    band = spans(rows(im, 0, h, 6, "mean"))
    band = max(band, key=lambda r: r[1] - r[0]) if band else None
    if band:
        bt, bb = band
        bh = bb - bt + 1
        print(f"VIDEO BAND   rows {bt}..{bb}   height {bh}px   centre y={(bt + bb) / 2:.1f} "
              f"(canvas centre {h / 2:.0f}, offset {(bt + bb) / 2 - h / 2:+.1f})")
        print(f"             band aspect {w / bh:.3f}:1")
        print(f"             Palmier: transform.height = {bh / h:.6f}")
        print(f"             for a 16:9 source, transform.width = {bh / (w * 9 / 16):.5f}\n")

    # 2. header text above the band
    if band and bt > 20:
        hdr = spans(rows(im, 0, bt - 4, 200, "max"), min_height=8)
        if hdr:
            bb2 = bbox(im, hdr[0][0], hdr[-1][1] + 1)
            pitches = [hdr[i + 1][0] - hdr[i][0] for i in range(len(hdr) - 1)]
            pitch = sum(pitches) / len(pitches) if pitches else 0
            # Derive the line count from block height / pitch rather than run count:
            # thresholding merges adjacent lines whose descender gap is only 1-2px,
            # so len(hdr) under-reports a 3-line block as 2.
            block_h = bb2[3] - bb2[2]
            n_lines = round((block_h - pitch) / pitch) + 1 if pitch else 1
            print(f"HEADER BLOCK {n_lines} lines   bbox x[{bb2[0]},{bb2[1]}] w={bb2[1] - bb2[0]} "
                  f"y[{bb2[2]},{bb2[3]}]   centre y={(bb2[2] + bb2[3]) / 2:.1f}")
            if pitch:
                fpx = pitch / 1.03
                print(f"             line pitch {pitch:.1f}px  ->  font size approx {fpx:.0f}px")
                print(f"             Palmier: fontSize = {fpx * 1080 / h:.2f}, "
                      f"lineSpacing = {(pitch - fpx * 1.17) * 1080 / h:+.1f}")
            print(f"             widest line {bb2[1] - bb2[0]}px "
                  f"({(bb2[1] - bb2[0]) / w * 100:.0f}% of canvas width)")
            print(f"             Palmier: transform.y = {((bb2[2] + bb2[3]) / 2) / h:.4f}\n")

    # 3. captions inside the band
    times = args.caption_at or [dur * p for p in (0.15, 0.45, 0.75)]
    print("CAPTIONS")
    ests = []
    for t in times:
        ci = grab(args.reel, t, str(tmp / f"c{t:.2f}.png"))
        lo = int(h / 2 - h * 0.06)
        hi = int(h / 2 + h * 0.06)
        b = bbox(ci, lo, hi, 235)
        if b:
            asc = b[3] - b[2]
            ests.append((asc / CAP_RATIO, (b[2] + b[3]) / 2))
            print(f"  t={t:6.2f}s  x[{b[0]},{b[1]}] w={b[1] - b[0]}  y[{b[2]},{b[3]}] "
                  f"centre y={(b[2] + b[3]) / 2:.0f}  glyph h={asc}px  "
                  f"-> font approx {asc / CAP_RATIO:.0f}px")
        else:
            print(f"  t={t:6.2f}s  no caption in the centre band")
    if ests:
        f_est = min(e[0] for e in ests)
        c_est = sum(e[1] for e in ests) / len(ests)
        print(f"\n  Take the SMALLEST font estimate: {f_est:.0f}px. Larger samples are lines "
              f"whose descenders (g, y, p) inflate the glyph box.")
        print(f"  Caption centre y={c_est:.0f}  ->  Palmier transform.y = {c_est / h:.4f}")
        print(f"\n  ==> Palmier: fontSize = {f_est * 1080 / h:.2f}")
        print(f"      Both conversions are already applied here (glyph height -> font px -> "
              f"canvas points). Do not divide it again.")
        print(f"      Assumes you rebuild on the reference's own canvas ({w}x{h}). "
              f"For a different canvas height H, use {f_est:.1f} * 1080 / H.")
        print(f"      Treat it as a starting value: the ink-to-em ratio varies by string, so "
              f"confirm with capture_frame and nudge by a point if needed.")


if __name__ == "__main__":
    main()
