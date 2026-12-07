# The 2.5D Animator

This is the only engine in the lab that we wrote ourselves: a small set of
Python scripts (numpy + OpenCV + Pillow) that take flat illustrations and
render them as **living 2.5D animation** — PNG frame sequences that the film
engine then uses as moving backgrounds under the kinetic typography.

It exists because the film pipeline we adopted
([EGSECDA/vocaloid-style-mv-pipeline](https://github.com/EGSECDA/vocaloid-style-mv-pipeline))
animates characters by *swapping static poses* — and static poses pasted into
a moving film read as stiff. Everything here is a **closed-form function of
time** (`frame = f(t)`), which makes renders deterministic, frame-exact, and
resumable after crashes — a property the whole lab came to depend on.

## Technique breakdown

**Layer splitting.** An illustration is decomposed into animation layers —
hair front, hair back/tails, face/body, foreground elements — using colour
predicates (e.g. the red/pink hair families), pastel region-growing, and a
cel-region pass in which the dark line art acts as a barrier that partitions
the silhouette into painted regions. Regions that touch the colour core are
accepted wholesale; a torso guard and skin subtraction keep dresses and faces
out of the hair layer. For the Pomme rig, layers came from
[See-through](https://github.com/shitagaki-lab/see-through) decomposition
instead (experiment 02).

**Hair sway.** A per-column sinusoidal mesh warp with **root→tip phase lag**:
each column's displacement is weighted by a "hang weight" (mobility ramp from
the hair root to the tip) and phase-shifted by its distance from the root, so
tips move last and farthest — the difference between hair that slides and
hair that *swings*. Drill/twin-tail masses additionally sway as semi-rigid
curls with tip lag.

**Blink.** A smooth vertical remap (squash) inside the eye boxes — not a
pasted closed-eye sprite. Where a character's eyes are closed or half-lidded
in the source art, the blink degrades gracefully to a gentle droop, or is
skipped; the art is never redrawn.

**Wind model & gust envelope.** Ambient motion is driven by a wind signal
(slow summed sines) plus a **gust train**: Gaussian swells (σ ≈ 0.6 s)
scheduled on the song's measured downbeat grid. Hair amplitude, grass sway,
and particle density all read the same envelope, so the whole scene visibly
*breathes harder* on chorus downbeats without ever step-locking to the beat.

**Breathing, parallax, camera.** Subtle scale breathing, three-depth parallax
(background least, character mid, foreground grass most), and slow eased
push-ins/pans. For seamless loops, camera paths ping-pong and every cycle
length is made an integer over the loop duration.

**Choreography system** (`pomme-rig/render_dance.py`, generalised in
`render_seq.py`). For the dancing-character era: data-driven key tracks per
song section — weighted bounce with squash-on-landing / stretch-on-rise,
per-bar side steps (legs lead, skirt lags), wand pumps locked to individual
mora onsets, anticipation crouch → jump with apex on the downbeat, a two-beat
360° twirl, and energy "dip windows" (×0.45) under sad lines. Mouth shape
follows the vocal RMS envelope gated to lyric spans; blinks are seeded on a
musical timer.

**Plate builder** (`override/build_plates*.py`). Normalises arbitrary
illustrations to uniform 1920×1080 plates *without cropping or stretching the
art*: the artwork sits whole and sharp over an extended canvas made from
itself (cover-upscale, heavy blur, slight darkening) with a soft drop shadow
— a framed-illustration look.

**Render supervisor** (`override/render_supervisor.py`). Launches the engine
renderer in bounded frame ranges, detects the first missing frame after a
crash/restart, discards a possibly truncated boundary frame, and resumes.
This is how a 3 h 10 min local render survived two machine restarts with
zero frames lost (experiment 06).

## How the pieces evolved

- **`pomme-rig/` — Generation 1 (Lucky Bon Bon)**
  - The basic rig (`render_rig.py`: breathing, blink, sway), the dance
    choreography proof (`render_dance.py`), and its generalisation to
    per-shot sequences for a full song (`render_seq.py`)
- **`living-scene/` — Generation 2**
  - Animating one whole illustration as a *place*: asset building + keying
    (`build_assets.py`), layer prep (`prep_layers.py`), and the
    seamless-loop scene renderer (`render_scene.py`) — river sparkle, cloud
    drift, grass waves, petals
- **`override/` — Generation 3**
  - Production hardening: the plate builder (`build_plates.py`,
    `build_plates_full.py`), the proof animator (`animate_scenes.py`), the
    full-song animator with multi-figure hair zones and panel-strip
    micro-scenes (`animate_full.py`), and the render supervisor
- **`timing-helpers/` — Support**
  - `parse_midi.py` — mora grids from an author's vocal MIDI; `build_lrc.py`
    — timed LRC generation for the typography engine

## Usage pattern

These are project scripts, not a one-click library — paths and parameters
live at the top of each file. The general flow:

```
prepare plates/layers → run the animator → PNG sequence per shot
→ feed the sequence to the typography engine as moving backgrounds
```

## Requirements

- Python 3.12
- `numpy`, `opencv-python`, `Pillow`
- `ffmpeg` for encoding the sequences
