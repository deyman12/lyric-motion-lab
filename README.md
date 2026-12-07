# lyric-motion-lab

**A public lab of lyric-video experiments: a hand-rolled 2.5D illustration animator (numpy/OpenCV) meets kinetic typography — from a stiff first pilot to a full fan MV. Code, build notes, and honest failure reports included.**

## What this lab is

This repository documents a series of lyric-music-video experiments built in
December 2026 by **Andi** (director, curator, final verdict on every proof) and
**brader** (engineering, rendering, and most of the mistakes). Each experiment
started as a short proof, was judged on whether the motion *felt alive*, and
either graduated to a full-song production or was killed and documented.

Nothing here is a product. It is a lab notebook with working code: what we
tried, what it cost, what broke, and what we would do differently. The failures
are kept on purpose — the Animate-X report in
[`experiments/02-pomme-comes-alive`](experiments/02-pomme-comes-alive/NOTES.md)
is worth more than most of the successes.

## The core idea

Every project in this lab eventually ran into the same wall:

> **A background that has to sync to the song becomes annoying. A background
> that doesn't move becomes wallpaper.**

The working answer we converged on is a division of labour:

- **Typography carries the sync.** Lyric timing is measured (forced alignment,
  the song author's own vocal MIDI, whisper as a cross-check — in that order of
  trust) and the kinetic type engine performs exactly on the beat/mora grid.
- **Scenes carry the mood.** The visuals underneath are *alive but unsynced*:
  hair swaying in a breeze, drifting clouds, sparkling water, a slow parallax
  camera. Their motion **energy** follows the song (gusts swell on downbeats,
  choruses get more movement than verses) without ever pretending to lip-sync
  or step-lock to it.

Once those two jobs were separated, the films stopped fighting the music.

## Pipeline overview

Every full production in this lab runs the same five stages:

1. **Source & timing** — Get the song, the *official* lyrics (author-published
   text always wins over ASR), and a trustworthy timing grid: forced alignment
   (MMS) on a separated vocal stem, the author's vocal MIDI when a kit provides
   one, faster-whisper word timestamps as cross-check. Build a bar-snapped
   beat grid (librosa) and a section map.
2. **Plates & layers** — Prepare the visual material at a uniform 1920×1080:
   either generated plates, or owner-supplied illustrations normalised by the
   *plate builder* (artwork kept whole over a blurred extension of itself).
   Split illustrations into animation layers (hair front/back, face/body,
   foreground) with colour/region masks bounded by the line art.
3. **2.5D animation** — The hand-rolled animator in [`animator/`](animator/)
   renders a PNG sequence per shot: hair mesh-warp sway with root→tip phase
   lag, remap blinks, breathing, parallax camera moves, particles, and a wind
   model whose gusts are scheduled on the song's downbeat grid. Everything is
   a closed-form function of *t*, so any frame can be re-rendered alone.
4. **Typography engine** — The frame sequence is fed into the film engine
   (JIZURA kinetic typography from
   [EGSECDA/vocaloid-style-mv-pipeline](https://github.com/EGSECDA/vocaloid-style-mv-pipeline),
   not included here) as moving backgrounds; lyric plans, colour script, and
   post (bloom/boil/grain) are layered on top. The text layer is never touched
   by scene effects — lyrics stay sharp.
5. **Render & verify** — Deterministic frames are rendered in section chunks
   with an auto-resume supervisor (a crashed or reclaimed machine loses at
   most the in-flight chunk), concatenated, muxed with the song audio, and
   verified with ffprobe (exact duration, exact frame count) before anything
   is called "done". A per-section contact-sheet review gate happens before
   the final encode.

### Running an experiment end-to-end (the short version)

1. Pick a **15–30 s proof window** — usually Chorus 1 — and lock its timing
   grid first. Never build a full song before the proof is approved.
2. Prepare plates/layers for that window only.
3. Animate the window; render the typography pass; verify with ffprobe.
4. **Human verdict.** If the motion feels stiff, the answer is never "render
   the rest anyway" — fix the motion model first (this lab has the corpses to
   prove it).
5. On approval, extend: full-song timing, section→scene mapping, choreography
   or energy tracks per section, chunked render, review gate, final encode
   (a CRF 15 master + a light share encode).

## Repository tour

- **[`animator/`](animator/)** — The 2.5D animator source code — the only
  real "engine" we wrote ourselves. Start with its README.
- **[`experiments/`](experiments/)** — One folder per experiment, each with
  a `NOTES.md`: goal, inputs, method, result, what we learned. Read in order
  for the full story.
- **[`samples/`](samples/)** — Where sample clips live — attached to GitHub
  Releases, not stored in git (see its README).
- **[`CREDITS.md`](CREDITS.md)** — Every external project, tool, song, and
  artist this lab stands on.

## Requirements

**Core (the animator):**

- Python 3.12
- `numpy`, `opencv-python`, `Pillow`
- `ffmpeg` (encoding, verification)

**Typography / film stage:**

- Node.js + Playwright with Chromium (the film engine renders in a browser)
- The film engine itself: EGSECDA/vocaloid-style-mv-pipeline (external, see
  CREDITS.md) — *not* vendored into this repo

**Timing stage:**

- `librosa` (beat grids), `faster-whisper` (ASR cross-checks), `yt-dlp`
  (source audio), `gdown` (author kit downloads)

**Optional:**

- A Google Colab T4 session speeds up the browser render enormously
  (≈3.9 fps vs ≈0.6 fps on local software rendering) — when you can get one.
  See the survival notes under *Key lessons*.

## Experiment index

- **00 — [Warm-ups](experiments/00-warmups/NOTES.md)**
  - Song: Nick Jonas — "Introducing Me"; PIXY — "Legacy"
  - What was tried: VS Code kinetic lyric videos on a WebGL engine; a custom
    "Midnight Slate" theme; Lytune variant trials
  - Outcome: Completed; established the proof-first workflow and the "frame
    must feel full and alive" bar
- **01 — [Lucky Bon Bon pilot](experiments/01-lucky-bon-bon-pilot/NOTES.md)**
  - Song: Chopil — "Lucky Bon Bon" feat. Hatsune Miku
  - What was tried: 30 s pilot on the vocaloid pipeline; original character
    Pomme as pose-swapped sprites; MMS forced alignment
  - Outcome: Delivered (30.000 s, 900 frames, + native vertical). Poses read
    as stiff — the problem that drove everything after
- **02 — [Pomme comes alive](experiments/02-pomme-comes-alive/NOTES.md)**
  - Song: (same)
  - What was tried: See-through layer decomposition → hand-rolled 2.5D rig
    (5 s test) → 15 s dance choreography; Animate-X pose-driven test
  - Outcome: Rig route works and dances on the beat. **Animate-X failed at
    its DWPose front-end on chibi proportions (detector 0.005 vs 0.3
    threshold) — zero frames produced; route closed with evidence**
- **03 — [Lucky Bon Bon full MV](experiments/03-lucky-bon-bon-full-mv/NOTES.md)**
  - Song: Chopil — "Lucky Bon Bon"
  - What was tried: Full 203 s MV: 64 shots, dancing Pomme throughout,
    chunked local render after two Colab sessions were reclaimed mid-job
  - Outcome: Delivered and verified (6,090 frames). Director's verdict: good
    film, but an ever-present character becomes *annoying*
- **04 — [School remake](experiments/04-school-remake/NOTES.md)**
  - Song: (same)
  - What was tried: No character; 10 generated Japanese-school daylight
    backgrounds; camera/light animation in-engine
  - Outcome: 30 s proof delivered, then **killed by the director**: generated
    backgrounds missed his taste, and still images forced to "sync" felt
    wrong. Dead end — documented
- **05 — [Living Scene](experiments/05-living-scene/NOTES.md)**
  - Song: (same)
  - What was tried: One animated 2D scene (a girl *inside* a riverside
    painting), 2.5D layers, seamless 15 s loop, wind coupled to the downbeat
    grid
  - Outcome: Proof delivered; the decoupling principle proved out. Project
    then pivoted to a new song with owner-supplied art
- **06 — [Override](experiments/06-override/NOTES.md)**
  - Song: Yoshida Yasei — "Override" (Kasane Teto SV)
  - What was tried: Owner-supplied Pixiv illustrations as animated plates;
    timing from the author's vocal MIDI (204 BPM); crimson JIZURA typography
  - Outcome: 15 s proof approved "perfect" → **full 138.5 s MV delivered and
    verified (4,155 frames)** with 13 illustrations

## Key lessons

- **Proof-first, always.** Every full render in this lab was preceded by a
  15–30 s proof and an explicit human verdict. Every skipped or rushed gate
  cost more than it saved.
- **Curated art beats generated art (for characters).** The director rejected
  AI-generated character art outright ("jelek banget" — *really bad*) and
  began supplying illustrations he curated himself (Pixiv). The generated
  *background plates* survived longer, but were also eventually replaced by
  curated art. Generation is fine for plates and drafts; taste-critical
  character art belongs to a human curator.
- **Pose-driven AI has a body-proportion cliff.** Animate-X's DWPose front-end
  collapsed on a chibi driver (head ≈ ⅓ of body): YOLOX scored the character
  at 0.005–0.007 against the pipeline's 0.3 threshold, and even with the
  detector bypassed, elbows/wrists stayed under the visibility cutoff in
  11 of 12 sampled frames. No configuration fixes a front-end that cannot see
  its subject. Full report in experiment 02.
- **Cloud GPUs are weather, not infrastructure.** Colab T4 sessions were
  reclaimed mid-job (once mid-decomposition — the split head layers were lost
  with the VM disk) and the assign endpoint returned *Service Unavailable*
  for hours at a stretch. What survived: **deterministic frames** (any frame
  is a pure function of *t*), **chunked renders with skip-existing**, an
  **auto-resume supervisor**, and **downloading every stage's output off the
  VM immediately**.
- **Software rendering is the tax you pay for independence.** The same engine
  that rendered at 3.87 fps on a T4 crawled at ~0.55–0.7 fps under local
  SwiftShader — canvas readback, not drawing, is the bottleneck. Budget for
  it, chunk for it, or wait for GPU weather.
- **"Lossless" is not a size strategy.** A CRF 15 master of a grain-heavy
  1080p film is ~900 MB; a *truly* lossless CRF 0 encode would be several GB.
  The practical deliverable pair is a visually-lossless master (CRF 15–18)
  plus a CRF 23 share encode — at phone-viewing distance they are
  indistinguishable, and the master is what you upload (platforms re-encode
  anyway).

## Asset & copyright policy

**This repository contains code and documentation only.**

- **No song audio** is included. Obtain the songs from their official sources
  (linked in CREDITS.md).
- **No third-party illustrations** are included. The Teto illustrations used
  in experiment 06 were selected and supplied by the repo owner from Pixiv
  artists; they are **not** redistributed here. Bring your own art, and
  respect its terms.
- **No third-party code** is vendored. External engines and tools are linked,
  not copied, and keep their own licenses.
- These are **non-commercial fan works**. Follow each song author's terms —
  e.g. Yoshida Yasei's cover kit explicitly permits non-commercial use
  provided he is credited by name, and the Override film credits him.

## Credits

See [`CREDITS.md`](CREDITS.md) for the full list: the engines and skills we
used or studied (vocaloid-style-mv-pipeline, See-through, Animate-X, Lytune),
the open-source tools, the songs and their authors, and the characters.

## License

The original code and documentation in this repository are released under the
MIT License — see [`LICENSE`](LICENSE). Third-party components referenced or
linked from this repository retain their own licenses.
