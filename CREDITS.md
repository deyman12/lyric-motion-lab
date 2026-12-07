# Credits

This lab stands on other people's work. Everything below was used, tested, or
studied during the experiments; where something was only *tested* (and
rejected), that is stated plainly.

## Engines & skills

- **EGSECDA/vocaloid-style-mv-pipeline** — https://github.com/EGSECDA/vocaloid-style-mv-pipeline
  - **USED — the film chassis of experiments 01–06.** Its JIZURA
    kinetic-typography engine, Canvas2D scenes, WebGL2 post (line boil,
    bloom, grain) and Playwright capture rendered every Lucky Bon Bon and
    Override film. Its storyboard-first production discipline (concept →
    character bible → storyboard → build → review rounds) shaped our
    workflow. Not vendored here — clone it from its home.
- **shitagaki-lab/see-through** — https://github.com/shitagaki-lab/see-through
  - **USED — layer decomposition (experiment 02).** Split a single flat
    illustration of Pomme into rig-semantic, occlusion-inpainted layers (hair
    front/back, face parts, clothing, the wand in the objects layer), which
    our hand-rolled 2.5D rig then animated.
- **antgroup/animate-x** — https://github.com/antgroup/animate-x
  - **TESTED, NOT USED.** Pose-driven animation failed at its DWPose/YOLOX
    front-end on a chibi-proportioned driver (detector score 0.005–0.007 vs
    the pipeline's 0.3 threshold; arms unrecoverable). Zero frames of any
    delivered video came from it. Full failure report:
    `experiments/02-pomme-comes-alive/NOTES.md`.
- **josskixg/lytune** — https://github.com/josskixg/lytune
  - **STUDIED / TRIALLED (experiment 00).** An HTML5 lyric-video studio
    (90 visual variants × 30 themes) rendered via Chromium CDP capture. Four
    15 s PIXY "Legacy" trials were produced with it; its browser-engine
    easing confirmed why our earlier per-frame PIL renders felt stiff. Its
    render pipeline informed later work, but no delivered film in
    experiments 01–06 runs on it.

## Tools

- **yt-dlp** — https://github.com/yt-dlp/yt-dlp
  - Downloading source audio/metadata from YouTube.
- **faster-whisper (SYSTRAN)** — https://github.com/SYSTRAN/faster-whisper
  - ASR word timestamps — section maps and timing cross-checks (always
    reconciled against official lyrics).
- **librosa** — https://github.com/librosa/librosa
  - Beat grids and tempo analysis.
- **gdown** — https://github.com/wkentaro/gdown
  - Downloading the song authors' public Google Drive kits.
- **Playwright** — https://github.com/microsoft/playwright
  - Browser capture for the film engine renders.
- **FFmpeg** — https://github.com/FFmpeg/FFmpeg
  - All encoding, muxing, contact sheets, and verification (with ffprobe).

Also part of the timing toolchain, credited here in text: **UVR / MDX-Net**
vocal separation and **MMS forced alignment** (Meta's Massively Multilingual
Speech models) for mora-level lyric timing in the Lucky Bon Bon pilot.

Infrastructure note: renders ran locally and on **Google Colab** (Tesla T4)
via the official `google-colab-cli`, authenticated with gcloud ADC.

## Music sources (YouTube)

- **ラッキーボンボン (Lucky Bon Bon)** — Music & Lyrics: **Chopil**; Vocal:
  **Hatsune Miku** — https://youtu.be/Qdo3-hoAdzE
  - Experiments 01–05. The author's public Drive cover kit (off-vocal mixes,
    vocal stems, official lyrics) supplied the authoritative lyric text.
- **オーバーライド (Override)** — Music & Lyrics: **Yoshida Yasei** (吉田夜世);
  Vocal: **Kasane Teto SV** — https://youtu.be/LLjfal8jCYI
  - Experiment 06. The author's Drive kit supplied the vocal MIDI used as
    ground-truth timing, plus off-vocal mixes. The kit's terms (利用規約）
    permit non-commercial use with Yoshida Yasei credited by name; the film
    credits him. Note: the kit contains **no lyrics file** — the film's lyric
    text is the official published lyrics (YouTube description, cross-checked
    against JOYSOUND, KKBOX and Sekaipedia).

## Characters & illustrations

- **Pomme （ポム）** — an *original* character created for these experiments
  (design bible in the project archives; experiments 01–03, 05). Not based on
  any existing character.
- **Kasane Teto** — an UTAU character by **Twin Drill**. The illustrations of
  Teto used in experiment 06 were drawn by **various Pixiv artists**,
  selected and supplied by the repo owner. They are the artists' works, are
  **not** included in this repository, and all rights remain with their
  creators.
- **Hatsune Miku** — a VOCALOID character by Crypton Future Media; she is the
  vocalist of "Lucky Bon Bon" and appears in this lab only as that credit.

## License note for third-party components

The MIT License in this repository (see `LICENSE`) covers only the original
code and documentation written for this lab. Every project, tool, song, and
illustration credited above retains its own license and terms; nothing in
this repository relicenses anyone else's work.
