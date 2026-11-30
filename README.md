# LazyScheduler

For people whose work is mostly recurring: it keeps track of routine tasks that
land on business days rather than plain calendar dates — the second business day
of the month, the last Thursday, three business days before month end — and
quietly shifts anything that falls on a weekend or a Korean public holiday.
Alongside those you can drop in one-off deadlines and loose notes with no date at
all. Close the window and it keeps running in the background, sliding a soft
notification card into the corner of the screen a little before something is due,
so the whole thing stays out of your way until it actually has something to say.

![Overview](docs/home.png)

Adding a routine — pick how often, pick the rule, and it shows you the next five
dates before you commit.

There are two apps: a **Windows desktop app** (Python, a WebView2 window) and an
**Android app** (Kotlin, Compose). Sign in with Google and they show the same
items, settings and completions; both keep working offline and send their changes
up when a connection comes back. Reminders fire on each device on its own, so the
phone does not need the PC. Sync is optional — without signing in, the desktop app
is exactly what it was, and everything stays on your machine.

The design, including how edits from two devices are merged, is in
[docs/sync.md](docs/sync.md).

## Layout

```
main.py          entry point (--ui opens the window, --selftest checks a build)
version.py       the app version (must match the release tag)

core/            no operating system here; the phone app reuses these rules and this data format
  store.py       reading/writing data.json, backups, revision, the client payloads
  recur.py       recurrence rules, business days, Korean holidays
  syncdoc.py     how an item looks in the cloud, and which fields changed (docs/sync.md)
  tokens.py      colours, weights, metrics — the one place they are defined

desktop/         the PC app, shared by Windows and macOS
  app.py         HTTP API (see "API contract"), scheduler, notification decisions
  ui.py          the window process (pywebview: WebView2 on Windows, WKWebView on macOS)
  toast.py       the notification cards: drawing (Pillow), stacking, lifetime, motion
  updater.py     auto-update from GitHub Releases
  cloudauth.py   Google sign-in on the PC → Firebase session (docs/sync.md §6)
  cloudsync.py   sends the outbox to Firestore and pulls changes (docs/sync.md §5)
  ipc.py         how the service and the window process reach each other
  paths.py       where every file lives (resources vs. user data)

platforms/       what differs per OS; `from platforms import cards` loads the current one
  win/           Win32 layered card windows, tray, registry autostart, DPAPI, window moving/zoom
  mac/           NSPanel card windows, menu bar icon, LaunchAgent, keychain, window moving/zoom
                 (each has system · cards · tray · window · autostart with the same functions)

assets/          things the app ships with: app.ico, fonts/Paperlogy-*.ttf, fonts/Manrope (digits and Latin in the window)
web/             the window itself: index.html, app.js (sentence field · today drum · calendar · forms), sky.js
                 (day / night light), when.js (sentence parser), style.css, fonts/*.woff2
tools/           things you run while developing (see below)
tests/           pytest; tests/vectors holds the recurrence cases (shared with the phone app)
docs/            screenshots for this file; sync.md is the PC ↔ phone sync design
firebase/        Firestore security rules and config (deploy with the Firebase CLI)
android/         the Android app (Kotlin, Compose, Firestore SDK)
```

Your own schedule never lives here — it is in `%APPDATA%\LazyScheduler\` (macOS: `~/Library/Application Support/LazyScheduler/`).

## API contract

The window talks to the service only through the HTTP API, and any other client
(a phone app) should do the same.

- `GET /api/ping` → `{api, schema}`. `api` goes up only on a breaking change
  (a field removed or its meaning changed); adding fields is not breaking.
- `GET /api/overview` → today's view. It also carries `hotkey: {spec, ok}` (whether the global
  "sentence field anywhere" key could be registered on this PC; `ok: null` = not used / not supported), `durations`
  (`{name key: minutes}` this PC learned, only names with 3+ samples) and `holiday_state: {until, got}` (last year the
  business-day calendar knows, last download of the holiday table). `upcoming` looks `upcoming_days` (28) ahead. Items in `tasks` carry only
  `store.PUBLIC_TASK_FIELDS`; storage-only fields such as `done_dates` stay on disk.
- `GET /api/occurrences?from=YYYY-MM-DD&to=YYYY-MM-DD[&kind=routine,...]` →
  `{rev, items: [{id, date, time, done}]}`. Join with overview items by `id`.
- `rev` is a fingerprint of `data.json`. It changes whenever the data changes and
  only then, so a client can keep what it fetched until `rev` moves.
- Requests that change items or settings (`POST /api/task…`, `POST /api/settings`)
  accept `?ov=1`; the reply then also carries `overview`, the same body as
  `GET /api/overview` after the change, so a client doesn't have to ask again.

## Development

```
python -m pytest                  run the tests
python tools/build.py             build release/LazyScheduler(.zip)
python tools/gen_tokens.py        rewrite the :root block in web/style.css
python tools/build_fonts.py       assets/fonts/*.ttf  ->  web/fonts/*.woff2
python tools/gen_icon.py          redraw assets/app.ico and web/icon*.png
```

`gen_tokens.py` and `build_fonts.py` both take `--check`, which exits non-zero
when the generated files are out of date; the test suite runs them that way.
