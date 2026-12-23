# WARTENUMMER – montage pipeline

Turns a 5-minute screen recording of Google Maps (German immigration offices and their reviews) into a
60-second film sequence that starts as a calm documentary shot and ends in a glitching, twirling mess.

```
../videos/tour_20261203_2054.mp4        raw screen recording (1280x900, no audio)
        │
        │  prepare_video.py  (reads config.yaml, uses anonymize.py)       ← Python
        ▼
output/prepared_video.mp4               60 s: cut, sped up, reviewer names blurred
output/timeline.json                    where each clip starts in that video
        │
        │  td/build_touchdesigner.py                                       ← TouchDesigner
        ▼
TouchDesigner network                   city names, "A147", review quotes (Text TOPs),
                                        noise tearing, twirl, RGB split, pixelation, grain
        ▼
output/wartenummer_td.mov               rendered from TouchDesigner
        ▼
DaVinci Resolve                         sound, grade, final export
```

Rule of thumb: **anything about *what is shown* (cuts, speed, blurring) lives in Python + `config.yaml`;
anything about *how it looks* (text, glitch, vortex) lives in TouchDesigner.** Blurring is baked into
`prepared_video.mp4`, so nothing downstream can un-blur it.

## Files

| file | what it is |
|---|---|
| `config.yaml` | **the file to edit**: source video, clip list (cut points, speed), blur settings |
| `prepare_video.py` | cuts the clips, blurs names, writes `output/prepared_video.mp4` and `output/timeline.json` |
| `anonymize.py` | the blurring logic (find reviews in each frame, blur names) |
| `td/build_touchdesigner.py` | script you run inside TouchDesigner; builds the whole network incl. overlays |
| `pyproject.toml`, `uv.lock` | Python dependencies (opencv, numpy, pyyaml), managed with uv |
| `output/` | everything generated (git-ignored): video, timeline, contact sheet, renders |

## 1. Setup (once)

Needs [uv](https://docs.astral.sh/uv/) and `ffmpeg` (with `ffprobe`) on your `PATH`
(macOS: `brew install uv ffmpeg`). Optional: `tesseract` for the OCR leak check described below.

```bash
cd wartenummer        # the project folder
uv sync               # creates .venv and installs the dependencies from pyproject.toml
```

Every Python command below is run with `uv run`, so there is no environment to activate.

## 2. Cut and blur: `prepare_video.py`

```bash
cd wartenummer                                    # the project folder
uv run prepare_video.py                           # render output/prepared_video.mp4 (~1 min)
uv run prepare_video.py --sheet         # also output/prepared_sheet.png: a frame every 2 s
uv run prepare_video.py --debug-boxes   # outline what would be blurred instead of blurring
uv run prepare_video.py --only luebeck_reviews --out output/test.mp4   # render one clip
open output/prepared_video.mp4                    # watch it (macOS; use xdg-open on Linux)
```

It prints the resulting timeline (clip, source range, speed, resulting duration, total length). `--only`
renders a single clip and does not overwrite `timeline.json`.

### Changing the cut: `config.yaml`

```yaml
source: ../videos/tour_20261203_2054.mp4   # relative to config.yaml
output: output/prepared_video.mp4
fps: 30
crf: 16                                    # x264 quality, lower = bigger/better

anonymize:
  reviewer_names: true      # blur avatar + name + "Local Guide · N Rezensionen" of each review
  account_avatar: true      # blur your Google-account "A" at the top right
  account_avatar_rect: [1212, 4, 62, 56]    # x, y, w, h
  bottom_fade: true         # soft blur at the bottom edge of the review list (see below)
  strength: 14              # blur sigma; higher = less recognisable

clips:                      # played back to back, in this order
  - {name: berlin_search, start: 4.0, end: 11.0, speed: 1.5, blur: true}
  ...
```

Per clip:

| key | meaning |
|---|---|
| `name` | any unique name; overlays in TouchDesigner refer to it |
| `start`, `end` | seconds **in the source recording** |
| `speed` | 1.5 = 1.5x faster, 0.6 = slow motion. Output length = (end-start)/speed |
| `blur: true` | run the name detector. **Leave on for every clip**: even search and place-card clips briefly show the previous place's reviews while loading |
| `rects: [[x,y,w,h]]` | extra blur boxes fixed on screen for the whole clip |
| `follow: [{stars: N, rect: [x, dy, w, h]}]` | blur box that *moves with the scroll*, see "Names inside review text" |

Current cut (60.3 s): Berlin (search → place card with ★2,9 → reviews) · Lübeck (search → card ★1,9 → mostly 1★
reviews) · Stuttgart (search → card ★1,6 → 1★ reviews → zoom out of the map).

**Finding cut points:** adjust `start`/`end`, run with `--sheet`, and look. To browse the *source*, make a contact
sheet of a window, e.g. 42 s starting at 100 s:
`ffmpeg -ss 100 -t 42 -i ../videos/tour_20261203_2054.mp4 -vf "fps=1,scale=300:-1,tile=6x7" -frames:v 1 sheet.png`
(one tile per second). Cut points are approximate on purpose: a second here or there rarely matters.

### How the blurring works (`anonymize.py`)

Every review in the Maps sidebar has the same layout relative to its star row: avatar and name sit just above it.
For each frame the script finds the yellow first star of every review (small, roughly square, yellow, at
x≈100–125), then blurs the block above it (avatar, name, "Local Guide · 12 Rezensionen"). Because it works per frame it
follows the scrolling. No OCR or ML, so it is deterministic. Also blurred:

* your Google account avatar (top right, fixed rectangle);
* the bottom strip of the sidebar *while a review list is showing*. A review that is half scrolled in at the bottom
  has its name visible before its stars are, so the detector can't see it yet. Costs a soft smear at the bottom of the
  list; turn off with `bottom_fade: false` if you accept the risk.

Colour thresholds are loose on purpose because the sidebar sometimes washes out (pale stars); size and shape rules keep
yellow bits of photo avatars from triggering it.

### Names inside review text: `follow:`

Names written *in* a review (e.g. "bei Herrn Ahmed vom Sicherheitspersonal") aren't detected automatically. Because
text scrolls, a fixed box would miss it, so `follow` attaches a box to a review's star row:

```yaml
- {name: luebeck_reviews, start: 100.0, end: 112.0, speed: 1.2, blur: true,
   follow: [{stars: 5, rect: [297, 74, 97, 28]}]}
```

Meaning: for any review with exactly **5** filled stars, blur a box at x=297, **74 px below its star row**, 97×28 px.
(The review is picked by its star count because that's the only visible property that tells it apart; it only works if
one review in the clip has that count.) To place a new one: run `--debug-boxes`, extract a frame, read off x and the
vertical distance to the star row, adjust until the magenta box covers the word. If the anchor row is briefly covered
(e.g. by the search dropdown), the box is held in place for up to 1.5 s (`HOLD_FRAMES` in `anonymize.py`).

### Checking the blur (do this before publishing anything)

1. `--sheet` and look at `output/prepared_sheet.png`, or just watch the video, especially the review scrolls.
2. `--debug-boxes` shows green boxes (names), magenta (tracked text boxes), orange (bottom strip). Any readable name outside a box is a miss.
3. Optional automatic check: OCR the sidebar of the finished video for leftover header text (`Rezension`, `Local Guide`)
   with `tesseract`. I did this over the whole current video: no hits. OCR only catches header lines, not names in text.

Known gaps: photos inside reviews are not blurred (a few show people from behind); names inside review text need a
`follow:`/`rects:` entry each; I only checked the three places in the current cut.

## 3. TouchDesigner: `td/build_touchdesigner.py`

**Status: written for TouchDesigner 2025.x but not run, because it can't be driven from outside.** It sets
every parameter through helpers that print `WARN …` and carry on if a name differs, so expect to fix a few things
by hand. The twirl/vortex maths was prototyped in NumPy and looks right; everything else needs your eyes.

### Run it

1. Render `prepared_video.mp4` first (step 2). The script also reads `output/timeline.json`.
2. Open `td/build_touchdesigner.py` and set `PROJECT` at the top to the absolute path of this project folder.
3. TouchDesigner: new project, `Alt+T` (Textport), paste and Enter (use the same absolute path):
   ```python
   exec(open('/absolute/path/to/wartenummer/td/build_touchdesigner.py', encoding='utf-8').read())
   ```
4. Read the Textport output. `WARN` lines name the node and parameter to set by hand.
5. Re-running rebuilds `/project1/wartenummer` from scratch (hand edits in it are lost, so copy nodes out first).

### What it builds

```
source (Movie File In) ─┐
                        ├─ displace ─ [Text overlays: ovNN_text → _pos → _fade → _over, one chain each]
tear_noise (Noise TOP) ─┘                                   └─ twirl (GLSL TOP) ─ out (Null) ─ record (Movie File Out)
```

* `tear_noise` is 4 px wide and full height, so the displacement is constant along each row: horizontal tearing.
* `twirl` is a GLSL TOP (TouchDesigner has no built-in Twirl node); its code is in the Text DAT `twirl_pixel`:
  vortex + radial RGB split + pixelation + grain, all scaled by one progress value.
* Overlays come *before* the twirl, so the glitch eats the text. To keep text clean, wire the last `ovNN_over` into `out`.

### Controls (the **Wartenummer** parameter page of the container)

| slider | does |
|---|---|
| Auto (timeline) / Manual progress | Auto: progress follows the timeline. Off: scrub by hand with *Manual progress* (0–1) |
| Start (s) / End (s) | picture is clean until Start, fully destroyed at End |
| Curve | 1 = linear ramp; 2+ = slow start, violent end |
| Tear / Tear noise period / speed | horizontal displacement strength and character |
| Twirl / Radius / Vortex centre X, Y / Vortex wander | the vortex: angle at the centre (radians), size, position, drifting |
| RGB split | chromatic aberration |
| Pixel block @end | pixelation block size at full progress (creeps in after 55 % progress) |
| Grain | per-frame noise |

Start values (`Start 34`, `End 60`, `Twirl 14`, `Tear 0.06`, `Grain 0.3`, `Pixel 16`) are guesses. Tune by eye.

### Overlays: `OVERLAYS` list at the top of the script

```python
dict(text='A147', clip='stuttgart_reviews', at=0.5, dur=2.6, x=0.22, y=0.30,
     size=185, color=PINK, font=PS, flicker=True)
```

| key | meaning |
|---|---|
| `text` | the text; `\n` for line breaks (Text TOPs don't wrap by themselves) |
| `clip`, `at` | when it appears: `at` seconds after the start of that clip (from `timeline.json`). Or use `t=` for an absolute second |
| `font` | `PS` (Press Start 2P), `SK` (Silkscreen), `VT` (VT323) are pixel fonts bundled in `td/fonts/` (SIL OFL, loaded by path); `IM` is Impact; or any installed family name. Keep wide fonts small: a 4-letter A147 is about `size` × 1.0 px per letter in `PS`, ×0.75 in `SK`, ×0.5 in `IM`, ×0.4 in `VT`, and is cut off at the frame edge |
| `dur` | seconds visible (0.15 s fade in/out) |
| `x`, `y` | offset of the text centre from the frame centre, as fractions of the frame (x +0.2 = right, y −0.4 = low). The map is the right ~60 % of the frame; the review sidebar the left ~35 %, so quotes sit at x≈+0.2 |
| `size`, `color`, `font` | font size in px, (r,g,b) 0–1, font name |
| `flicker` | stutters on/off, for nervous numbers |

Currently: city names (BERLIN, LÜBECK, STUTTGART), "A147" growing from small in Berlin to huge at the end, and three real
1★ reviews about waiting, shown without names (taken from `abh.db`; they come from offices like these but not necessarily
these exact three). Because times are anchored to clip names, re-cutting the video moves the overlays with it, but
re-run `prepare_video.py` first so `timeline.json` is current, then re-run the TouchDesigner script.

Not done: highlighting "Wartezeit" inside a quote (a Text TOP has one colour; layer a second Text TOP by hand), text
background boxes (add Rectangle TOPs by hand).

### Render

On the `record` Movie File Out TOP: switch **Record** on at timeline frame 1 and off at frame 1800 (30 fps × 60 s). Output:
`output/wartenummer_td.mov`. The script sets the timeline to 30 fps, 1800 frames.

## 4. Typical workflows

* **Change what's shown** (cut, speed, another city): edit `clips:` → `prepare_video.py --sheet` → check → re-run the
  TouchDesigner script (so overlays re-anchor).
* **A name slipped through**: find the frame, `--debug-boxes`, add `follow:` or `rects:` to that clip.
* **Change look or text**: TouchDesigner sliders, or edit `OVERLAYS` and re-run the script.
* **Different recording**: change `source:`; every `start`/`end` and every coordinate in `anonymize.py` assumes the
  1280×900 Google Maps layout, in German, so a different window size breaks the detector (geometry constants at the
  top of `anonymize.py`).

## 5. Troubleshooting

| symptom | likely cause |
|---|---|
| `ModuleNotFoundError: cv2` | you ran plain `python3`; use `uv run prepare_video.py` (after `uv sync`) |
| name readable for a few frames | its star row was faded or covered. Check with `--debug-boxes`; loosen the star filter in `star_rows()` (`anonymize.py`) |
| a blur box where there shouldn't be one | something yellow in the sidebar matched; tighten size limits in `star_rows()` |
| TouchDesigner: many `WARN` lines | parameter names differ in your version; set those by hand |
| overlays missing in TouchDesigner | `output/timeline.json` is missing: run `prepare_video.py` (without `--only`) |
| video in TouchDesigner is black | check `PROJECT` at the top of the script and the `source` node's File parameter |

## 6. Things to keep in mind

* `output/` and `.venv/` are git-ignored (`uv.lock` is committed); the source recording stays in `../videos/`.
* The film uses real reviews. The overlays are unattributed on purpose; keep it that way unless the reviewers consented.
* Always eyeball the blur on the final export. The detector is good, not perfect.
