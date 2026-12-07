"""Resilient full-song engine render: PNG-sequence output with auto-resume.

render_frames.mjs in raw mode crashes intermittently ("page.evaluate:
Target crashed") on long ranges, losing the whole mp4 segment. Writing a
PNG sequence instead persists every finished frame; this supervisor scans
for the first missing frame and re launches the renderer there until all
4155 frames exist. The last existing PNG is deleted before each resume in
case a crash truncated it.
"""
import os
import subprocess
import sys
import time

PROJECT = "/home/hatch/workspace/override/project"
OUTDIR = os.path.join(PROJECT, "render", "frames_full")
TOTAL = 4155
STEP = 500
LOG = os.path.join(PROJECT, "render", "frames_full_supervisor.log")
os.makedirs(OUTDIR, exist_ok=True)


def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def existing():
    have = set()
    for fn in os.listdir(OUTDIR):
        if fn.endswith(".png") and fn[:6].isdigit():
            have.add(int(fn[:6]))
    return have


def main():
    attempt = 0
    while True:
        have = existing()
        missing = [n for n in range(TOTAL) if n not in have]
        if not missing:
            log(f"COMPLETE: all {TOTAL} frames present after {attempt} launches")
            return
        m = missing[0]
        # the frame just before the gap may be a truncated write: drop it
        if m > 0 and (m - 1) in have:
            os.remove(os.path.join(OUTDIR, f"{m-1:06d}.png"))
            m -= 1
        end = min(m + STEP, TOTAL)
        attempt += 1
        log(f"launch {attempt}: frames {m}..{end} (have {len(have)})")
        t0 = time.time()
        with open(os.path.join(PROJECT, "render", f"frames_full_run{attempt}.log"), "w") as lf:
            rc = subprocess.run(
                ["node", "tools/render_frames.mjs", "--url", "engine/index.html",
                 "--out", "render/frames_full", "--start", f"{m}f", "--end", f"{end}f",
                 "--fps", "30", "--workers", "1", "--mode", "raw", "--allow-software"],
                cwd=PROJECT, stdout=lf, stderr=subprocess.STDOUT).returncode
        have2 = existing()
        log(f"launch {attempt} rc={rc} in {time.time()-t0:.0f}s, now have {len(have2)}")
        if attempt > 60:
            log("ABORT: too many launches")
            sys.exit(1)


if __name__ == "__main__":
    main()
