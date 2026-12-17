#!/usr/bin/env python3
"""Master a reel's audio to a loudness target under a hard ceiling, picture untouched.

Usage:
    python3 master-loudness.py IN OUT [--target -12] [--ceiling -0.1]
    python3 master-loudness.py IN --measure [--target -12] [--ceiling -0.1]

One tool, two moments in the pipeline:
  * before the edit: master the camera source into a new .mov beside it, so every clip
    Palmier cuts from it already plays at delivery loudness during editing
  * after export: master the Palmier render into a -mastered .mp4, the gate that holds the
    number whatever changed in the app (music, volumeDb, which lines made the cut)

The OUT extension picks the audio codec: .mov gets 24-bit PCM, .mp4/.m4v gets AAC 320k,
.wav writes audio only. Video is always stream-copied, never re-encoded.

Gain is solved against the measured result rather than computed once, so the loudness the
limiter shaves off is put back. The ceiling is checked on the encoded audio, because AAC
creates inter-sample peaks a sample limiter never sees; if it overshoots, the limiter
ceiling drops by the overshoot and the pass repeats.

Every run ends with a JSON summary carrying "verdict": PASS or FAIL against the target
(within 0.5 LU) and the ceiling, and exits 1 on FAIL. --measure does only that, writing
nothing, so it works as a verification gate on any file. A raw Palmier render of a
mastered source normally reads about 0.0 dBTP from AAC overshoot; only when a clip was
raised above 0 dB or audio overlaps does a peak there point to clipping, which no master
can undo.
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

RATE = 48000
OVERSAMPLE = 192000  # limit at 4x so the ceiling holds between samples, not just on them
# alimiter latency=1 cancels its lookahead delay, so a frame-exact loop stays frame-exact
LOUDNESS_TOL = 0.15  # LU; ebur128 reports to 0.1
GATE_TOL = 0.5       # LU; how far a finished file may sit from target and still PASS
MAX_PASSES = 6

CODECS = {
    ".mov": (["-c:a", "pcm_s24le"], ".wav"),
    ".mp4": (["-c:a", "aac", "-b:a", "320k"], ".m4a"),
    ".m4v": (["-c:a", "aac", "-b:a", "320k"], ".m4a"),
    ".wav": (["-c:a", "pcm_s24le"], ".wav"),
}


def ffmpeg(*args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-y", *args],
                       capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"ffmpeg failed:\n{r.stderr[-2000:]}")
    return r.stderr


def measure(path):
    """Integrated LUFS, loudness range, true peak and sample peak of the first audio stream."""
    log = ffmpeg("-i", str(path), "-map", "0:a:0",
                 "-af", "ebur128=peak=true+sample:framelog=quiet", "-f", "null", "-")
    summary = log[log.rfind("Summary:"):]

    def grab(pattern):
        m = re.search(pattern, summary, re.S)
        if not m:
            sys.exit(f"could not read {pattern!r} from ebur128 summary:\n{summary}")
        return float("-inf") if m.group(1) == "-inf" else float(m.group(1))

    return {
        "lufs": grab(r"I:\s+(-inf|-?[\d.]+) LUFS"),
        "lra": grab(r"LRA:\s+(-inf|-?[\d.]+) LU"),
        "true_peak": grab(r"True peak:\s+Peak:\s+(-inf|-?[\d.]+)"),
        "sample_peak": grab(r"Sample peak:\s+Peak:\s+(-inf|-?[\d.]+)"),
    }


def audio_streams(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a",
                          "-show_entries", "stream=index", "-of", "json", "--", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return len(json.loads(out)["streams"])


def verdict(m, target, ceiling):
    ok = abs(m["lufs"] - target) <= GATE_TOL and m["true_peak"] <= ceiling
    return "PASS" if ok else "FAIL"


def master(src, dst, target, ceiling):
    codec_args, tmp_ext = CODECS[dst.suffix.lower()]
    if audio_streams(src) > 1:
        print("note: more than one audio stream; only the first is mastered and kept")

    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "raw.wav"
        ffmpeg("-i", str(src), "-map", "0:a:0", "-c:a", "pcm_f32le", "-ar", str(RATE), str(raw))
        before = measure(raw)
        print(f"source   {before['lufs']:.1f} LUFS  {before['true_peak']:.1f} dBTP")

        gain, limit_db = target - before["lufs"], ceiling
        audio = Path(tmp) / f"mastered{tmp_ext}"
        for n in range(1, MAX_PASSES + 1):
            chain = (f"aresample={OVERSAMPLE},volume={gain:.2f}dB,"
                     f"alimiter=limit={10 ** (limit_db / 20):.5f}:attack=1:release=60:level=false:latency=1,"
                     f"aresample={RATE}")
            ffmpeg("-i", str(raw), "-af", chain, *codec_args, str(audio))
            m = measure(audio)
            print(f"pass {n}   gain {gain:+.2f} dB, limiter {limit_db:.2f} dB  ->  "
                  f"{m['lufs']:.1f} LUFS  {m['true_peak']:.1f} dBTP")
            miss, over = target - m["lufs"], m["true_peak"] - ceiling
            if abs(miss) <= LOUDNESS_TOL and over <= 0:
                break
            if over > 0:
                limit_db -= over + 0.05
            gain += miss
        else:
            print(f"warning: did not converge in {MAX_PASSES} passes; muxing the last one")

        if dst.suffix.lower() == ".wav":
            ffmpeg("-i", str(audio), "-c:a", "copy", str(dst))
        else:
            ffmpeg("-i", str(src), "-i", str(audio), "-map", "0:v?", "-map", "1:a",
                   "-c:v", "copy", "-c:a", "copy", "-map_metadata", "0",
                   "-movflags", "+faststart", str(dst))

    final = measure(dst)
    final["verdict"] = verdict(final, target, ceiling)
    print(json.dumps({"output": str(dst), **final}, indent=2))
    return final


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("input", type=Path)
    ap.add_argument("output", type=Path, nargs="?")
    ap.add_argument("--target", type=float, default=-12.0, help="integrated LUFS (default -12)")
    ap.add_argument("--ceiling", type=float, default=-0.1, help="true peak dBTP (default -0.1)")
    ap.add_argument("--measure", action="store_true", help="measure only, PASS/FAIL, no output")
    a = ap.parse_args()

    if not a.input.is_file():
        sys.exit(f"no such file: {a.input}")

    if a.measure:
        m = measure(a.input)
        m["verdict"] = verdict(m, a.target, a.ceiling)
        print(json.dumps({"input": str(a.input), "target": a.target, "ceiling": a.ceiling, **m},
                         indent=2))
        sys.exit(0 if m["verdict"] == "PASS" else 1)

    if a.output is None:
        sys.exit("give an OUT path, or pass --measure")
    if a.output.suffix.lower() not in CODECS:
        sys.exit(f"OUT must end in one of {', '.join(CODECS)}")
    if a.output.resolve() == a.input.resolve():
        sys.exit("refusing to overwrite the input; Palmier references source files in place")

    sys.exit(0 if master(a.input, a.output, a.target, a.ceiling)["verdict"] == "PASS" else 1)


if __name__ == "__main__":
    main()
