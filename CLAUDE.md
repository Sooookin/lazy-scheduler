# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

LazyScheduler: a Korean business-day-aware to-do/routine app. Two clients share one data model:
a **desktop app** for Windows and macOS (Python, pywebview window + HTTP service, repo root) and an **Android app**
(Kotlin/Compose/Firestore, `android/`). They sync through Firebase; the design is in `docs/sync.md`
and is the reference for anything touching sync, data shape, or merging.

Code comments, docstrings, UI strings and commit messages are in Korean. Match that. Commit subjects
are short Korean summaries, often tagged with the platforms touched, e.g. `… (PC · 휴대폰)`.

## Commands

```
python -m pytest                           all Python tests
python -m pytest tests/test_recur.py -k <name>   one test
python tools/dev.py                        restart the app from source with web/ hot reload (LS_DEV=1)
python tools/dev.py --stop                 stop the running service + window cleanly
python tools/gen_tokens.py [--check]       regenerate the :root block in web/style.css from tokens.py
python tools/build_fonts.py [--check]      assets/fonts/*.ttf -> web/fonts/*.woff2 (Paperlogy 300-500 + Manrope digits/Latin, tabular digits baked in)
python tools/shots.py [home cal ...]       screenshot screens into design/shots/ using seeded temp data
python tools/smoke.py [--exe <built exe>]  launch the app for real (temp data, ports 18777/18779) and screenshot window + card
python tools/site_demo.py                  rebuild docs/demo (homepage view-only preview: web/ copy + fake read API) and docs/card.png; rerun after UI changes before a release
.venv-build/Scripts/python.exe tools/build.py   release build (PyInstaller lives only in .venv-build)
git tag -a vX.Y.Z -m "..." && git push origin main vX.Y.Z   publish: GitHub Actions tests, builds, releases

cd android && ./gradlew test               Kotlin unit tests (incl. the shared recurrence vectors)
cd android && ./gradlew installPerf        release-equivalent build on the phone (debug builds are laggy; judge speed on perf)
cd android && ./gradlew testDebugUnitTest --tests '*ScreenShots'   phone screens rendered on the JVM (Robolectric) -> android/app/build/shots/
```

- `tools/dev.py` only hot-reloads `web/`; after changing any `.py` file, rerun it.
- Releases come only from `.github/workflows/release.yml` (tag `v*`): bump `version.py` first
  (`tools/check_version.py` fails the run otherwise). The annotated tag message becomes the release notes
  and the in-app "새 버전으로 바꿨습니다" popup. Never upload a release by hand: installed apps
  (`desktop/updater.py`) only take releases that carry both the zip (`platforms/<os>/system.ASSET`:
  `LazyScheduler-win.zip`, `LazyScheduler-mac.zip`) and its `.sha256`. Renaming an asset strands every install that
  looks for the old name, silently (a missing hash reads as "no release"), and installs that stay off for weeks
  miss any one-release overlap: so every release keeps carrying old names (`LazyScheduler.zip` for Windows ≤ 2.5.0).
  The workflow needs the repo secret `FIREBASE_CONFIG` (contents of `firebase/config.local.json`).
- Before `tools/build.py`, the running exe must be stopped via the API (`tools/dev.py --stop`, or
  `POST /api/quit` with the `X-TM-Token` header from `%APPDATA%\LazyScheduler\ipc.key`), not by killing the process.
- `tests/conftest.py` redirects `%APPDATA%` to a temp sandbox before any import, because modules resolve
  data paths at import time (`desktop/paths.py` honours `APPDATA` on macOS too). Any new test entry point or
  script that imports app modules must do the same; the user's real schedule is in `%APPDATA%\LazyScheduler\`
  and must never be touched. `LS_PORT_BASE` moves the service/window ports so a second copy can run beside
  the installed app (`tools/smoke.py` uses both).
- macOS builds only happen on a Mac: `.github/workflows/mac.yml` (branch `mac` or manual run) tests, builds
  `LazyScheduler.app` and smoke-tests it; results are annotations + artifacts. There is no Mac here.

## Architecture

### Processes (desktop)
`main.py` is the single entry point for every role, which matters because the release is one exe:
- no args → background **service** (`desktop/app.py`): HTTP API + static `web/` on `127.0.0.1:8777`, the reminder
  scheduler, the toast-card loop (`desktop/toast.py` on the main thread: Win32 message loop / AppKit run loop),
  tray, the sync thread (`cloudsync.py`), and the auto-updater (`updater.py`: checks GitHub Releases, stages +
  `--probe`s the new build, swaps it in only when no window use / reminder / card is near).
- `--probe`, `--apply-update` → the updater's roles, run from the *new* staged build (it replaces the app folder —
  the `.app` on macOS — keeps `<folder>.old`, rolls back if the new service doesn't open its port).
  `updater.PROBE_MODULES` + `system.PROBE_MODULES` must name real modules or every install refuses the update.
- `--ui` → the **window** process (`desktop/ui.py`, pywebview) on port 8779, which only renders the web UI.
- `--selftest` → writes a diagnostics file for broken builds.

The two processes talk only through `desktop/ipc.py` (ports, token header). The web UI talks to the service only
through the HTTP API (contract in README "API contract"; bump `app.API_VERSION` only on breaking changes).
The service injects a per-install token (and `data-os`, for macOS button order/wording) into `index.html`;
mutating requests must carry the token.

The web UI is plain scripts sharing globals, loaded in order: `when.js` (sentence parser), `device.js` (the machine
parts: optical spacing `OPT`/`optRun`, the engraved clock `CLOCK`, the perforated board `PEG`, the `SUNDIAL`, the
Upcoming `Belt`, `rise`), `app.js` (today drum · upcoming · calendar · all items · settings · the detailed editor
`Form` · API), `sky.js` (day/night light: `relight`/`themeTo`). The first `load()` waits for `DOMContentLoaded` so a fast API reply can't render before
`sky.js` exists. Nothing may run a CSS animation forever (it keeps the whole window
compositing at 60fps); slow ambient motion is stepped from JS timers that stop while the window is hidden.

### Layers
- **`core/`, platform-free** (`store`, `recur`, `syncdoc`, `tokens`): no OS imports here.
  The Android app re-implements these rules and data format in `android/.../core/`.
- **`desktop/`**: the PC app shared by Windows and macOS (`app`, `ui`, `toast`, `updater`, `cloudauth`,
  `cloudsync`, `ipc`, `paths`). No `ctypes`/AppKit here — ask `platforms`.
- **`platforms/win/`, `platforms/mac/`**: the same five modules each — `system` (processes, single instance,
  secrets, release zip layout), `cards` (transparent card windows + event loop + screen info; the drawing stays
  in `desktop/toast.py`), `tray`, `window` (move/max/hide/zoom of the pywebview window), `autostart`.
  `from platforms import cards` lazily loads the current OS's module; `tools/build.py` bundles the package whole.
  Only macOS can import `platforms.mac` (PyObjC), only Windows `platforms.win.window/cards/autostart`.

### Data and sync invariants (`core/store.py`, `docs/sync.md`)
- `data.json` is the PC's source of truth; `state.json` is device-local (fired alerts) and never synced.
  Some settings are shared (`syncdoc.SHARED_SETTINGS`), view preferences stay per-device.
- Items have stable uuid `id`, UTC `updated`, and deletes leave tombstones — never hard-delete.
- All read-modify-write goes through `store.transaction()`. When signed in, it diffs before/after and
  appends **field-level** ops to `sync-outbox.json` (written before `data.json`, rolled back if the save fails).
  Remote changes are applied with `transaction(record=False)` / `store.apply_remote` so they aren't echoed back.
- Never overwrite whole cloud documents; send only changed field paths. `done_dates`/`skip_dates` are lists
  on disk but `{date: true}` maps in Firestore.
- `store.SCHEMA_VERSION` must equal `syncdoc.SCHEMA`; a higher remote `schema` is shown but not written.
- Firestore rules (`firebase/firestore.rules`) mirror `store.clean_task` limits; change both together.

### Cross-platform contracts enforced by tests
- **Recurrence**: `tests/vectors/recurrence.json` and `suggest.json` are the spec for `recur.py` *and*
  `android/.../core/Recur.kt` / suggestions. A rule change isn't done until both `pytest` and `./gradlew test` pass.
- **Sentence parser**: `tests/vectors/when.json` is the spec for `web/when.js` *and* its line-for-line port
  `android/.../core/When.kt` (JS quirks copied on purpose: UTF-16 offsets, JS `\s`, `new Date` overflow). The editors'
  "이름 = 문장" reading (`readName` in `app.js`, `Draft.readName` in `Editor.kt`) must stay in step.
- **Design tokens**: `tokens.py` is the only source of colours/weights/metrics. `web/style.css`'s `:root`
  block is generated (don't hand-edit between the markers), `desktop/toast.py`/trays read it directly, and
  `android/.../ui/Theme.kt` is hand-copied but checked by `tests/test_theme_kt.py`.
  `tests/test_design.py` also rejects off-scale font sizes/spacing in `style.css`.
- PC design grammar (2026-11 "해시계 판", built from the sundial prototype v1–28 the user approved step by step; the earlier
  XX redesign "렌즈와 앞날" is backed up in `design/handoff/xx-backup/`). One idea: the window is a cross-section of one
  physical product. The ground is a perforated board (`#peg` canvas, holes at pitch 24 from 8, kept clear of every panel,
  key and the dial; isolated holes dropped; repainted only after things stop moving - `PEG.paint`). On it the same
  material rises or sinks: what you touch or hold rises (today panel, keys, clock cell, Upcoming, calendar/all/settings
  panels, sheets), what holds things sinks (the Anytime tray, the dial face). Height ladder, each step brighter with a
  longer shadow: tray < Upcoming (`--sh-low`) < panels/keys (`--sh-panel`, `--sh-key`) < Today and floating things
  (`--sh-today`, `--sh-float`) < the lens. The Today edge is a half mound: box-shadow is clipped at the element border and so
  always leaves a seam (= a vertical wall = floating), so the slope is built from blurred layers behind the card - `.mnd::before`
  (the card shape pushed down-right in `--mshade`, blur 6) and `.mnd::after` (pushed up-left in `--mlight`, blur 6), a face
  (`.card::before`, inset 1, blur .7, colour-mixed 20% toward the board) and the satin grain on an unblurred, edge-masked
  `.card::after`; the card's `--sh-mound` adds a crisp 1px chamfer + contact shadow over sh-today × .35, so the side stands
  nearly vertical with only a short rounded shoulder (the user found the full mound too round). Light comes from the top left. Colours (2026-11-30, the user picked 'A3 백자와 파스텔 옥빛' on the canvas
  https://claude.ai/artifact/MqeJ5pp4teAHDSno44LAbg): the material is near-neutral porcelain (board #e4e5e1, between a yellow and a blue tilt),
  colour only where it means something - pastel jade (`--accent` #8fb89a, `--teal` #5a8466 for text) for now · done · new · the lens;
  late = one muted rose (`--late`, pastel `--lated` for filled dots). Shadows are warm grey (90,92,80), not teal. One texture, day and
  night, never eye-catching: hanji paper fibre (`web/tex/hanji.webp`, 2026-12-02 the user picked 'B 한지 섬유' at strength 2.8 on the
  texture board https://claude.ai/artifact/5y14VUfLE6cQwXQA4TJbY1): a 1024 tile of short, thin, near-straight fibres plus a little
  high-pass noise, white/black at alpha ≤ .085 (mean .0085), lossless WebP 435 KB, drawn at `--gsz` 512 CSS px. Unglazed (`--grain`)
  and glazed (`--satin`) surfaces use the same one image (one decode, one GPU texture); served with a one-day cache like fonts.
  (Before: grain.png + satin.png by day, nothing at night.) Panel shadows (`sh-panel/low/dial/tray/face/well`) are 'between wall and fillet':
  the old wall layers ×.7 plus a rounded-shoulder layer set ×.4 (generated literally into tokens.DEPTH).
  Spacing: one gap, 16, for the window margin and between panels; header 48 (window buttons only, drag region).
  Radii are concentric by inset: window 28 > panel 12 (16 in) > lens 4 (8 in); keys 10, small 6 (`tokens.RADIUS`).
  The first row of every panel sits 28 below its top (drum `DPAD`, tray padding, belt `RT`).
  Type: Paperlogy 300/400/500 for Hangul + Manrope (2026-11-30, the user picked it on a specimen board) for digits, Latin and
  punctuation (`"Manrope L"`, unicode-range U+0021-007E + Latin-1 letters; space and · stay Paperlogy). `tools/build_fonts.py` bakes
  the tnum glyphs into the default digits so time columns line up and canvas measurements (OPT) match; liga/calt dropped. Toast cards,
  the tray and the taskbar badge draw with PIL, which has no font fallback, so `build_fonts.py` also writes
  `assets/fonts/LazyScheduler-Card-{300,400,500}.ttf` = Paperlogy with Manrope's digits/Latin grafted in (scaled to the same cap
  height, renamed per OFL); those are what the build ships. Sizes 36 (clock) · 16 (lens) ·
  13 (names, times, date, small heads) · 12 - names went 14 → 13 at the user's request (long names fit, less ink). Fixed markings are engraved, not printed: clock, date, lens text and month names carry
  `text-shadow: var(--tx-l|--tx-m)` (a soft shade off the upper-left lip, a light line on the lower-right lip; light from the top
  left), dial numerals `filter: var(--fx-s)` (the same as two drop-shadows - SVG text takes no text-shadow), dots a static relief
  layer `.r .dot::after` (`--eng-dot`) under their state shadows. All DEPTH pairs, so they blend with the light. Until 2026-12-01
  these were SVG lighting filters (a blurred glyph height map lit per pixel): in the real window (1.15 device px per CSS px) they
  left staircases on curves and re-ran a ten-step filter on every repaint - the user asked for state-of-the-art anti-aliasing and
  speed, so they are gone; do not bring filters back for text. Day = unpainted cut, night = cut filled with light paint and very
  shallow walls (legibility is a floor). Engraved text is weight 500 thickened with a same-colour `-webkit-text-stroke` (clock 1px, lens .35, date
  .2 - more clogs small Hangul). Spacing of engraved digits is optical (`OPT` in `device.js`: ink side-bearings measured
  on a canvas, gaps = G × side-shape factors, round sides ~.86, open 4/7 ~.8, period .6); task names stay printed.
  Rows: [dot 16] 12 [name 14] … [time 14, right]; row 36 (`RH`), lens slot 96 (`WH`). Dots are engraved and matte: open =
  a 2.2 ring groove, late = pastel rose pit, done = pastel teal pit, no check; hovering fills the centre pale teal;
  finishing closes the ring inward like an iris (box-shadow only).
- Home layout: left column 240 (`.side`, fixed): clock cell (raised, 72; time left, date right as two lines - weekday "MON" 12 tracked over "11.30" 16 - topped and
  baselined with the digits (Hangul weekdays looked busy at 13);
  a Braun-like bezel: the cell is board material and an off-white enamel window `--dial/--dial2` sits 6 inside it, recessed by
  `--sh-win` (inner shading only), no gloss. The frame is a real transparent `border:6px` on `.band::before`, never an inset box:
  at zoom 0.92 x a fractional DPR an inset box snaps its two edges separately and one side ends up a device pixel thicker; the digits are a deep warm-grey engraving, `--tx-l`),
  four keys 44 (+ · 달력 · 전체 · 설정 - plain jade strokes 1.4, not engraved (2026-11-30); the settings glyph is a toggle switch; the current view's key stays pressed in;
  pressing it again returns to today), the sundial centred in the rest above the day/night switch (`.dn`, 56×28 at the bottom-left of
  the column, bottom = the panels' bottom; canvas B '하늘 창' the user picked: the groove is a little sky - pale jade by day with a glowing
  sun knob, deep jade at night with three stars and a crescent made by a sky-coloured disc sliding over the knob; sky/sun colours are
  LIGHT pairs `sky1/sky2/sun/star` so sky.js blends them with everything else; clicking pins 낮 or 밤 (`paintDN`, called from
  `relight`); settings no longer has a screen-mode row (2026-12-02) - a stored `theme: auto` still follows Windows until the switch is pressed). The switch animates from its own `.on` state with raw day/night values
  (`--lit-*`, `--dp-*-0/1`), never the blended ones; its values and motion are the artboard's exactly (knob, shade disc, sky 420 ms
  `--move`, stars 260 ms), scaled ×1.25 to 80×40 (2026-12-01: at 64×32 it was 74 device px in the real window and looked coarse next
  to the 3× artboard), then every value ×0.7 to 56×28 (2026-12-06, the user: too big, and it kept the folded strip wide; knob 22,
  inset 3, travel 28; `sh-sky`/`sh-sun` scaled with it). Everything in it is compositor work: the knob only translates, the sun and moon faces with their glows are two
  stacked discs (`.kd` / `.kn`) crossfading, the night sky and its inset shadow are one `::before` fading in (the inset used to sit
  under the night layer, so the groove looked flat at night); box-shadow/background transitions stuttered while the page blended.
  Never stack two layers on the same antialiased edge (each edge pixel goes half-transparent per layer and the lower one shows as a
  ragged fringe - the user saw it at 1.15 device px): the `.dn` itself paints only the groove rim (`--dp-dnrim`), the day sky
  (`::after`) and night sky (`::before`) sit .6 inside it, and the moon's shade is clipped by a circle .5 inside the face (`.km`).
  Changing the light (`relight` in sky.js) blends
  for 0.56 s: materials, text and the DEPTH shadows number by number (`depthAt`; only the engraving filter ids switch
  at the midpoint - `test_depth_pairs_blend_number_by_number` keeps the pairs blendable). One colour step re-styles the whole page
  (any root variable change ≈ 11 ms in the real window, all of them ≈ 15-30 ms), so steps are spaced `LIGHT_STEP` 30 ms apart and
  the frames between stay free for the compositor. The pegboard is repainted on each colour step with that step's tones; the hole
  floor is translucent (`holeff`) so it follows the board, and sky.js blends the holes' visible CONTRAST, not their alpha (`holeTone`:
  alpha × hole-a × distance from the board, re-derived from the current board) - blending alphas, or crossfading old and new hole
  pictures, made the day highlights pop on the still-grey board mid-way (the user: holes darkening then vanishing). Measured: hole
  shade and highlight change monotonically both ways. Measured in
  the real WebView2 window with `long-animation-frame`: no missed frames after the first switch of a session; the very first use of a
  motion on a fresh install hitches ~100 ms while the GPU compiles shaders (Dawn), cached on disk since private mode is off.
  No View Transitions: while one runs the whole page is an unclickable picture, so the cursor over the switch just pressed turned
  into an arrow (the user noticed). `lightNow` also tells the window its background (`set_bg`) so a widening window never flashes.
  Right of the switch, a round fold key (`.fold`, 32) folds the column and the WINDOW itself (2026-12-01): `setFold` in app.js +
  `ui.fold_to` / `window.fold`. Band and dial sink (their shadows live on `::after` layers and fade by opacity; the body fades and
  moves -14px), the four keys FLIP into a vertical row at the top of a 56 strip (`body.folded .keyrow`, `--sidew`; `ui.FOLD_CSS` = `app.js` FOLD_CSS = 184, window.json
  stores `css` with the fold so an old record is rescaled; `composite:'add'` so they
  land on their `snapPx` offset), the fold key moves above the switch; `.main` keeps its width (pinned inline) and slides
  160 left (its `left` jumps and a WAAPI `transform` carries it - animating `left` re-laid-out the whole bay every frame) while the
  window's RIGHT edge follows on the same `--move` curve 30 ms later, so only bare board is ever cut (moving the
  left edge makes WebView2 shake the whole picture for a frame). Unfolding: the edge goes first, the panels follow `FOLD_LEAD` 110 ms
  later (70 let the panel touch the edge in the real window). The moving edge never resizes WebView2 (2026-12-02: a resize per step
  = swap-chain resize + full relayout per frame, and SetWindowPos stalled 14-28 ms on the window thread): `platforms/win/window.py`
  pins the WebView child at the WIDE size (Dock None + SetBounds, `_morph` / `_layout_child`), the visible edge is a window region
  (`SetWindowRgn`) stepped once per vsync (`DwmFlush`, `timeBeginPeriod(1)`; `_morph_region`, `_morph_resize` only as a fallback),
  and the real window resizes once - at the start of an unfold, at the end of a fold. While folded the WebView stays `FOLD_CSS` wider
  than the window (`hook_child`), so the page pins `body` to the visible part (`body{position:fixed; right:var(--clip)}`, `clipNow`);
  the window buttons (`.wins`) fade out and back in at the new corner. Heavy work never shares a frame with motion: the class flip
  and its relayout run a frame before anything moves (`LEAD` 32, the unfold's 64 ms beat), `prefold` (on pointerdown) promotes what
  will move, and the end is staged a frame apart (clip + unpin, then the hole crossfade once the clock cell, sundial and keys have
  settled). Measured in the real window with human-like clicks: no frame missed while anything moves, edge steps 13.3 ms apart,
  margin never under 15 px. The
  holes stay where they are on the board while the panels slide over them (`PEG.hold`, the canvas pinned at its width), then cross
  to the new layout's holes (`PEG.fade`, old picture on `#peg-old`, symmetric). Every layout repaint (`PEG.paint`) is such a soft
  crossfade, never a pop. Maximized or in a browser the window stays and `.main` widens instead.
  The folded width lives in `%APPDATA%\LazyScheduler\window.json` (`paths.WINDOW_FILE`): the window opens narrow from the start, its
  min size / `place_once` subtract it, zoom is computed as if unfolded, and the service injects `data-fold` into index.html - the
  window and page come from one record. The window's WebView2 is NOT in private mode (`webview.start(private_mode=False,
  storage_path=DATA_DIR\webview)`, 2026-12-01): pywebview's default private mode wiped localStorage (`ls.shelf`, `ls.morn`,
  `ls.eve`) on every launch, so the morning/evening door showed again after a restart. Hidden parts are `inert`
  (`SUNDIAL`, `device.js`: a pebble in a nightcap whose
  cap shadow is the hour hand; body shadow right under it as if lit from above; shadow pieces are drawn opaque in one
  group, blurred once, then faded once so overlaps never darken; teal arc = now → lens; marks for today's timed tasks;
  smiles and wobbles on finish, sleeps with z's when today is all done; hour marks are short engraved grooves at the rim only,
  r 64–73, 56 for 3 · 6 · 9 · 12 - a `tk` shade line plus a `tkl` light line offset down-right). Right of it the bay (`.main`): Today column and
  Upcoming in a 54 : 46 ratio (440 : 376 at the default size). Today panel fills the column; the Anytime tray under it has a
  fixed height (`shelfN` rows, default 5, the seam between them drags) whatever the item count - extra items scroll
  inside the tray one row per snap, the bottom edge fading under the rim (`.slist.over`). The lens is a plateau of
  the same material raised one more step, tinted light teal: line 1 dot · name 18 · time 18 (= 미루기), line 2 the
  left-time word, line 3 the groove bar (`lensBarHTML`/`lensFill`: an engraved slot whose teal fill is the time left
  until the task, measured from the end of the previous finished/passed task or the brief time; faint hour ticks).
  When every timed task today is done the lens shows only a teal finish dot and "n / n"; while late ones remain or nothing is
  scheduled there is no lens (no slogans - the user rejected '오늘 업무는 끝!').
  Door/미루기 answers take lines 2–3. Hovering a row in the three home lists rolls its time up and out and rolls '고치기' in at
  the same spot (staggered so the two never overlap); the day sheet keeps the side cell with the inline time edit. The clock cell is the home key (`goHome`: back to today, or reset the drum and belt).
  Upcoming looks 35 days ahead (`store.UPCOMING_DAYS`, every round of non-daily routines) in one column on a belt (`Belt` in `device.js`, `upBelt` in app.js): rows
  emerge from a slit at the bottom (roller radius 48) and wind into a slit at the top (10); each leaf (`.wk`, `.dd`, `.dgn`,
  rows) is projected onto the roller (up to θ 1.22, then straight on at that slope) so it squashes and slides under the slit's lip
  and is cut by the box edge - no fading. Since 2026-11-30 Today (`drumBelt`, rollers 12/32, rows keep their content position in
  `transform` with `transform-origin` at their own top, the belt only adds `translate`/`scale`; `DRUM_USER` while the hand has
  scrolled, back to `drawDrum._home` 1.5 s after it leaves) and Anytime (`anyBelt`, 8/24) are the same belt: no rebuild per wheel
  step (that rebuild made a hovered row cross-fade into a double image). Rollers and slits exist only when the content overflows;
  a ResizeObserver re-measures when the box height changes; a critically damped spring drives it; one wheel step = the
  next day head, trackpad follows then snaps, drag on gaps flings. 2026-12-07 (the user: scrolling felt stiff and the settle
  after it stuttered; measured per frame in the real window): a wheel step `kick`s the spring to w × distance so it starts at full
  speed and eases out exponentially (a resting spring moved 1-3 px in its first four frames); the trackpad follows on a fast spring
  (w 40) and, once its input decays (momentum), the belt computes where it would land (d / (1 - r)), picks the nearest stop ahead
  and glides there on `traj` (x = D(1 - (1 - s)³), T = 3D / v, continuing the current speed) - no second move 160 ms after the
  momentum ends; the slow tail is not rounded to device pixels (rounded, rows crept 1 px at 13-107 ms intervals) but eases
  toward the final whole-pixel position (`place(fine)`, below `FINE` 1.5 px per frame). Measure with `upBelt().off` per frame,
  not a row's translate (rows squash on the rollers). Leaves move with the individual `translate`/`scale`
  properties so `patchKids`' FLIP (`transform`) composes; `offIn` adds the belt offset (`_by`). Days in a week are split by
  a 3px groove (`.dd`), weeks by a wider groove (`.wk`), month names in teal above.
  Calendar, 전체, settings and the Form sheet live in the same bay as raised panels (the calendar's today cell: a pale jade wash
  with a 2px jade top line and a teal numeral - no raised plate, which touched the cell edge in the narrow Sunday column, 2026-12-06); inputs and segmented choices are
  shallow wells (`--sh-well`) with the chosen segment as a raised key; primary buttons are teal keys.
- Fold order (2026-12-02, the user loved the unfold - clock cell and sundial sinking in, then the column folding - and asked for
  folding to be its exact reverse): folding mirrors the unfold timeline in time (`FOLD_SEQ` 430): shadows withdraw first (sundial 0,
  clock 60), sundial sinks at 120, clock cell at 180, keys gather 338 + 24i (+ first), panels slide and the window edge follows at 430.
  Disappearing parts use a soft ease-in-out (the literal reversed curve started so slowly that the keys seemed to move first);
  moving parts keep `--move`. Measured visible order: sundial 245 ms → clock 298 → + key 352 → panels 445.
- Speed (2026-12-01, the user: "a plain to-do app must be light, no latency"; measured in the real window via CDP - long-animation-
  frame, Event Timing, tracing, LayerTree): idle = one clock timer, ~0% CPU. Resting things are never composited layers: drum rows
  sit with 2D `translate` (they used `translate3d` + `backface-visibility`, which made every row a layer and dragged the panels,
  header and clock cell into layers by overlap: 30 → 16 layers); rows get `will-change` only while their belt rolls (`.rolling`),
  transitions promote themselves. Hover sweeps and belt scrolling: no frame over 20 ms either way. Hover feedback waits only 40 ms
  (it waited 90-110). `replay` forces a reflow only when the animation is still running. While the window is hidden the WebView2
  memory target drops to Low (`window._memory`, renderer 105 → ~5-30 MB) and returns to Normal just before it is shown.
  Pixel grid: at 0.92 × 125% = 1.15 device px per CSS px controls landed on half pixels and their edges smeared over two rows;
  `snapPx` (app.js) nudges the switch, fold key, clock cell and four keys with a fraction-of-a-pixel `translate` so their top-left
  sits on a device pixel (re-run on resize, zoom, fold; skipped while they move; a re-snap glides 200 ms instead of jumping half a
  pixel, and the hidden clock cell is not measured while folded). Their SIZES are whole device pixels too (`sizePx`, 2026-12-07:
  the 56×28 switch was 64.4×32.2 device px and its right/bottom curves looked broken): the switch is derived from H = round(28k)
  and inset i = round(3k) (knob H - 2i, width 2H, travel H; stars, shade disc and press stretch scale by `--dn-s`), the fold key
  and the four keys round 32 / 44 to whole device px (`--fold-sz`, `--key-sz`). Judge anti-aliasing against a 4× supersampled
  render of the same screen (headless at DPR 4.6, box-downsampled), not by eye on the live window.
- Transitions (2026-12-02, the user: every transition perfectly smooth, physically paced; caching/precomputation welcome, memory may
  grow). Rule: prepare, then animate - the frame that builds something must not be a frame in which it moves. Sheets and dialogs
  (`openM`) and views (`setView`) are laid out and painted invisibly for two frames (`.prep` at opacity .001 / `.prep-v`,
  `twoFrames`) before their compositor transition starts (`.on` is set at once, so focus and shortcuts don't wait). The service
  injects the theme setting into index.html (`data-theme`, `app.theme()`) and sky.js starts from it: the page used to paint 'auto'
  first and blend to the pinned light on the first overview, ~50 colour transitions on every launch. Day/night: the first colour
  step waits a frame (the click frame only starts the knob); each step redraws the holes at cached positions with the tones sky.js
  just set (`PEG.now(holeNow())`; `PEG` keeps `measure` - positions, on layout changes - apart from `draw` - tones, no canvas
  re-allocation). A colour step still restyles the whole page (~10-15 ms), which is why the knob is compositor-only. The keep-clear
  test of the holes has a 1 px tolerance (a row lying exactly on a margin, y 128 between the clock cell and the keys, flipped with
  `snapPx` fractions). Pressables still animate `box-shadow` on the main thread: with a human click the 70 ms press is over before
  the click's heavy work, so the release only starts a frame late; moving their shadows to opacity layers was judged not worth
  the loss of the shadow's spring overshoot. Measure smoothness in the real window over CDP (scratch harness, not in the repo):
  trace, then count vsyncs where Chrome wanted a frame (`PipelineReporter` with an animation running, or dropped) but no
  `Display::DrawAndSwap` happened - gaps after everything stopped are idle, not jank; click like a hand (move, press, 90 ms,
  release - CDP's back-to-back press/release fires the click mid-press); CDP `Input` coordinates are CSS px (not × the 0.92 zoom).
  `tools/shots.py` never runs the rise (`#shot=` in the URL): under the headless virtual-time budget its frames never come and
  every shot was taken flat.
- Motion: one curve `--move` cubic-bezier(.22,1,.36,1); everything by transform/opacity/shadow. Pressables (keys, the clock
  cell, buttons, segments) use `--sh-key`/`--sh-press` (`--sh-band`/`--sh-band-dn`): the raised and pressed shadows have
  the SAME seven layers (3 outer · 2 rims · 2 inset) so box-shadow interpolates instead of jumping. Press = 70ms `--press`
  down to the board plus translateY(.5px) scale(.985), icon nudged away from the light; release = `--spring`
  (cubic-bezier(.3,1.45,.5,1)) rising a hair past rest and settling (~360ms). The current view's key stays down. On the first render the
  panels rise once from flat (`rise()`: band, keys, tray, Upcoming, Today, then the lens). Drum rows still move by
  2D `translate` (`drawDrum`, `HOLD` before the list moves), `patchKids` FLIPs kept rows; the clock rolls each changed
  digit strip and slides the optical gaps with it (`CLOCK`). Nothing runs while idle. A row that changes shape (lens ↔ row when a task is
  finished) is never cross-faded - two sizes of the same text overlapped (the user, 2026-12-05): `morphRows` puts the new row in place
  and FLIPs the dot, name and time from the old glyph boxes (size and colour too, `MORPH_MS` 420 on `--move`, the lens plate's curve);
  parts only the old lens had go in 80 ms, parts only the new one has come in after; if the pointer is over the new row, its time is
  not carried (the hover roll brings '고치기' there).
- Hand weight (2026-12-03, design canvas https://claude.ai/artifact/EY6vM71KnGu2hHr3jitwsE, the user picked '10 추천 조합'; its floating
  cursor was tried and rolled back 2026-12-04 at the user's request - the OS cursor stays). Hovering a raised pressable half-presses it
  (`--sh-half`, .42 of the way to `--sh-press`, same seven layers; clock cell `--sh-band-half`; `--settle` in, its spring out;
  `:not(:active)` so the press always wins; the fold key gets the shadow only - its `transform` holds its folded position). Under the
  hovered row the board sinks into a well (`.ruler`, `--sh-groove` / `--groove-f`) that glides row to row on a damped spring (`Glide` in
  device.js: k 300, ζ .62, solved analytically and handed to WAAPI as 8 ms keyframes so the compositor plays it; a retarget starts from
  the current position and velocity). Over the lens: no well, the lens half-sinks (`--sh-lens-half`) and a 4 px socket ring appears
  (`.lensbg.hov::before`, masked to the ring). The first lens hover on a fresh install hitches once while the GPU compiles the mask shader.
- Window: opens at 1200×620 at zoom 0.92 (`ui.ZOOM_MAX`, the whole UI one step smaller; inside = 1304×674 CSS px; widened from 1100
  on 2026-12-06 so calendar cells show more of each name) (`ui.DEFAULT_W/H`; native background = `tokens.LIGHT["base"]`); growing shows more,
  shrinking below `BASE` 960×592 zooms out (`ui.zoom_for`). `ui._zoom` starts at 1.0 (WebView2's own start) and every page load
  forces it: until 2026-12-01 it started at 0.92, so 0.92 was never actually applied at the default size.
- The phone has not moved to XX yet: `Theme.kt` copies `tokens.LIGHT_PHONE` / `TYPE_PHONE` / `COLOR` (the 2026-10
  "덜어냄" grammar: five sizes 44 · 20 · 15 · 13 · 11, 6.dp corners, 48dp rows). When the phone follows, fold those
  into `LIGHT` / `TYPE` and delete the `_PHONE` copies. `tokens.SPAN` (phone range bands) never uses a red hue.
- Screen colours come from `tokens.LIGHT` mixed between day and night by `applyLight(dk)` in `web/sky.js`
  (auto = Windows app mode, or fixed 낮 / 밤); names must match 1:1 between `tokens.py` and the `LIT` list in `sky.js`.
  Every key `k` with a night partner `k-n` becomes `--k`; text colours blend too. Shadows, gradients, engraving filter
  ids and hole tones live in `tokens.DEPTH` as (day, night) pairs, emitted as `--dp-k-0/1` + `--dp-keys`; sky.js blends their
  numbers (`--k`). No hex in style.css. Night = EXACTLY the 105 ms frame of the switch's motion board (canvas
  https://claude.ai/artifact/SC5j8dSTLh5dozKiEzzJdv, row B 하늘 창, p = .62 of --move), then one step more contrast at the user's
  request (darker places leaning on the 210 ms frame): board #696a69 (panels #6e6f6d, Today #72736f), recessed things (tray, clock
  window, sundial dish) in deeper groove sage ~#55635a, lens sage #6b7d6f, text #fafaf2 - body text ≥ 4.5 : 1 on every surface,
  secondary ≈ 4. The switch at night IS the 105 ms frame (groove #69776b with inset rgba(0,0,0,.456), moon glow
  `0 0 9.5px 1.8px rgba(255,248,225,.45)`, shade disc `mshd` #24312a at .62 nudged to (10.6, -9.2)). Moonlight on the screen: DEPTH
  `moon` (a faint warm light falling from the top left, body layer) and `glow` (a 6px cream halo on printed text; engraved text
  exempt). Night DEPTH whites ×2 and blacks ×.8 so the relief reads on mid grey; holes `hole-a` .24. Two earlier tries were rejected:
  everything deep jade (the end-state sky), then the darker 210 ms greys - the user wants the 105 ms colours themselves.
  Texture: the hanji fibre above, the same by day and night (`--grain` / `--satin` in style.css, no longer DEPTH pairs).
- `tools/shots.py` screen names must match `shotHook` in `web/app.js`.
- Holidays: `core/recur.py`'s table is hand-written and ends 2027. `.github/workflows/holidays.yml` (weekly; repo secret
  `HOLIDAY_API_KEY` = data.go.kr 특일 정보 key) runs `tools/fetch_holidays.py` and commits `docs/holidays.json` + `.sha256`
  only when they change. The service (`desktop/holidays.py`, every 20 h) downloads them from raw.githubusercontent.com,
  checks the hash and shape (`parse`), sets names (`recur.set_holiday_names`) and adds new dates to `data.json`
  `holidays` (so they sync to the phone), taking back only dates it added itself (device-local cache `holidays.json`).
  Settings shows "공휴일 YYYY년까지 · 받은 날" under 영업일 기준.
- Outside the window: reminder cards (`desktop/toast.py`) use the same material - corners 12, a 2px top line that follows
  the corners (teal / rose late, `_topline`), a teal-tinted shadow, 24-hour times. They always wear the NIGHT set (`tokens.NIGHT`,
  2026-12-02 the user: cards in "our night colours" whatever the window shows). Buttons 끝냄 · 30분 뒤 (`app.SNOOZE_MIN`; the next free
  slot search was dropped, `next_gap` stays for the window's '빈 시간') · 다음 영업일 (`app._later`; 열기 only when a card can't move). The tray icon
  carries the late count (red square) and the lens sentence as its tooltip (`app.glance`); the window's taskbar button
  gets the same count (`window.set_overlay`, ITaskbarList3; Dock badge on macOS). The global hotkey (setting `hotkey`,
  default ctrl+alt+space, per device; no settings row since 2026-12-02 - the stored value keeps working) is registered on the card message loop (`cards.set_hotkey`, WM_HOTKEY); pressing it
  asks the window process for a small always-on-top `#capture` window (`ui.open_capture`, body.capture shows only the
  field + panel); Enter adds and hides it, returning focus. macOS has no global hotkey yet (`hotkey_state().unsupported`).

### Config and secrets
`firebase/config.local.json` and `android/firebase.local.properties` are gitignored (copy the `.example`
files). The release zip deliberately bundles `config.local.json`: the desktop OAuth client is a public
client (PKCE), and access control is the per-uid Firestore rules. Don't strip it from builds.

`design/` holds throwaway HTML design explorations and screenshots; it is not part of any build.
