#!/usr/bin/env python3

"""Cut the Google Maps tour into a short montage and blur reviewer names.

    .venv/bin/python prepare_video.py                 # render output/prepared_video.mp4
    .venv/bin/python prepare_video.py --debug-boxes   # draw the blur boxes in green instead of blurring
    .venv/bin/python prepare_video.py --only luebeck_reviews   # render just one clip (quick test)
    .venv/bin/python prepare_video.py --sheet         # also write output/prepared_sheet.png (a frame every 2 s)

Everything is decoded/encoded through ffmpeg pipes, so there is no seeking drift and no
temporary files. Per frame: Anonymizer.process() -> encoder.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import yaml

from anonymize import Anonymizer

HERE = Path(__file__).resolve().parent


def probe_size(path: Path) -> tuple[int, int]:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height", "-of", "csv=p=0:s=x", str(path)], text=True).strip()
    w, h = out.split("x")
    return int(w), int(h)


def decode(src: Path, start: float, end: float, speed: float, fps: int, w: int, h: int):
    """Yield BGR frames for src[start:end], played at `speed`, resampled to `fps`."""
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{start}", "-t", f"{end - start}", "-i", str(src),
           "-vf", f"setpts=PTS/{speed},fps={fps}", "-an", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    size = w * h * 3
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        yield np.frombuffer(buf, np.uint8).reshape(h, w, 3).copy()
    p.stdout.close()
    p.wait()


def debug_draw(frame, anon: Anonymizer, review_scene: bool, follow=()):
    """Same geometry as Anonymizer.process, but outlines instead of blurring."""
    import anonymize as A
    if anon.account:
        x, y, w, h = anon.account_rect
        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
    if review_scene:
        for ys in anon.star_rows(frame):
            y0 = max(A.LIST_TOP, ys - A.HEADER_ABOVE)
            cv2.rectangle(frame, (A.SIDEBAR_X0, y0), (A.SIDEBAR_X1, ys - A.HEADER_BELOW), (0, 255, 0), 2)
        rows = anon.star_rows(frame)
        for x, y, w, h in (anon.tracked_boxes(frame, rows, follow) if follow else []):
            cv2.rectangle(frame, (x, y), (x + w, y + h), (255, 0, 255), 2)
        if anon.bottom:
            cv2.rectangle(frame, (A.SIDEBAR_X0, A.BOTTOM_FADE_FROM), (A.SIDEBAR_X1, frame.shape[0] - 1), (0, 200, 255), 2)
    return frame


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(HERE / "config.yaml"))
    ap.add_argument("--only", help="render only the clip with this name")
    ap.add_argument("--debug-boxes", action="store_true", help="outline blur areas instead of blurring")
    ap.add_argument("--sheet", action="store_true", help="also write a contact sheet PNG")
    ap.add_argument("--out", help="override output path")
    args = ap.parse_args()

    cfg_path = Path(args.config)
    cfg = yaml.safe_load(cfg_path.read_text())
    src = (cfg_path.parent / cfg["source"]).resolve()
    out = Path(args.out) if args.out else (cfg_path.parent / cfg["output"])
    out.parent.mkdir(parents=True, exist_ok=True)
    fps = int(cfg.get("fps", 30))
    w, h = probe_size(src)
    anon = Anonymizer(cfg.get("anonymize", {}))

    clips = cfg["clips"]
    if args.only:
        clips = [c for c in clips if c["name"] == args.only]
        if not clips:
            sys.exit(f"no clip named {args.only!r}")

    total = sum((c["end"] - c["start"]) / c.get("speed", 1.0) for c in clips)
    print(f"source {src.name} {w}x{h} -> {out.name}  ({len(clips)} clips, {total:.1f}s planned)")

    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}",
         "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", str(cfg.get("crf", 16)),
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)

    t = 0.0
    n_frames = 0
    timeline = {}
    for c in clips:
        speed = float(c.get("speed", 1.0))
        review = bool(c.get("blur", False))
        rects = c.get("rects", [])
        follow = c.get("follow", [])
        anon.reset()
        count = 0
        for frame in decode(src, c["start"], c["end"], speed, fps, w, h):
            if args.debug_boxes:
                frame = debug_draw(frame, anon, review, follow)
            else:
                frame = anon.process(frame, review, rects, follow)
            enc.stdin.write(frame.tobytes())
            count += 1
        dur = count / fps
        print(f"  {t:6.1f}s  {c['name']:<20} src {c['start']:>6.1f}-{c['end']:<6.1f} x{speed:<4} -> {dur:5.1f}s"
              f"{'  [blur]' if review else ''}")
        timeline[c['name']] = {'start': round(t, 3), 'dur': round(dur, 3)}
        t += dur
        n_frames += count
    enc.stdin.close()
    enc.wait()
    if not args.only:   # overlays in TouchDesigner anchor to these clip times
        (out.parent / 'timeline.json').write_text(json.dumps({'total': round(t, 3), 'clips': timeline}, indent=2))
    print(f"done: {n_frames} frames, {t:.1f}s -> {out}")

    if args.sheet:
        sheet = out.with_name(out.stem.replace("prepared_video", "prepared") + "_sheet.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out), "-vf",
                        "fps=1/2,scale=320:-1,tile=6x5", "-frames:v", "1", str(sheet)], check=True)
        print("contact sheet:", sheet)


if __name__ == "__main__":
    main()
