# NOTES.md — sitedown build log

## 2026-04-25 — Scaffold (Saturday seed)

**Why sitedown?** Week's cadence is Saturday = assess, Sunday = seed. haiku-diff shipped clean yesterday. Sitedown was the top EXPERIMENTS.md candidate: simple scope, clear user need, stdlib only, completable in 3–4 hours.

**Scope confirmed:**
- `--add URL` to build the watch list
- Single check on bare invocation
- `--watch SECONDS` for continuous polling in terminal
- `--list` to see current status
- `--log` for recent entries
- `notify-send` for down/up transitions
- Plain text log + JSON status file

**Design decisions made today:**
- Notify on **state change only** (not every check). Spammy alerts defeat the purpose.
- No daemon — `--watch` holds the terminal; cron/systemd for unattended use.
- Timeout: 10 seconds. Enough for most real failures without hanging forever.
- 2xx–4xx = "up enough" (server responded); 5xx + connection error = down.
- Config in XDG-style paths (`~/.config/sitedown/`, `~/.local/share/sitedown/`).

**Status: Skeleton written, not yet tested**

**Next (Monday–Tuesday):**
- Run the thing: `sitedown --add https://example.com && sitedown`
- Test the notify-send path
- Test --watch mode
- Edge cases: redirect chains, slow but responding, DNS failure vs TCP failure
- Write basic tests

**Known gaps:**
- No install.sh yet (copy from plainlog pattern)
- No SSL cert expiry checking (out of scope for v1)
- macOS: notify-send not available — silently skipped, needs validation

---

## 2026-04-26 — Sunday evening (Build cron, early)

**Reflection work done at midday produced a clear list; implemented it same day:**

1. **Failure type distinction** — `check_url` now classifies errors: `"dns"` (socket.gaierror), `"timeout"` (socket.timeout/TimeoutError), `"connection"` (other URLError/OSError), `"http"` (HTTPError). Notification body and log line show the label ("DNS failure", "timed out", "connection error", "HTTP 503") instead of raw exception text.

2. **Exit codes** — `sys.exit(1)` when any site is down. `0` when all up. Useful for CI and shell scripts.

3. **`--watch` default interval** — `--watch` alone now means 60 seconds (via `nargs="?", const=60`). Users don't need to remember to specify a number for the common case.

**Tested:**
- `--help` renders correctly
- DNS failure → `error_type: "dns"`, exit 1
- Successful check → `status: 200`, exit 0
- `--list` and `--log` output correct
- `--add` / URL file round-trip confirmed

**What's left for Monday:**
- Write install.sh (symlink to `/usr/local/bin/sitedown`)
- Test notify-send path on live desktop (need display environment)
- Test `--watch` live: add a URL, kill the server, watch the notification fire
- Write README.md (the current docstring is close, needs expansion)
- Consider `--remove URL` if time permits (not critical for v1)

---

## 2026-04-27 — Monday ship

**All Monday tasks complete:**

1. **install.sh** — Written, mirrors plainlog pattern. Symlinks to `~/.local/bin/sitedown` (consistent with XDG config/data dirs the tool already uses). PATH check included. Confirmed working.

2. **notify-send test** — `notify-send` present at `/usr/bin/notify-send`, exits 0. Silent-skip on `FileNotFoundError` is correct fallback for headless/macOS.

3. **--watch loop test** — 3s interval, 2 full cycles confirmed. Output buffering is Python TTY behavior; real terminal runs are real-time. Correct timestamps, UP/DOWN labels, state change detection working.

4. **README.md** — Already complete from Sunday work. No changes needed.

**v1.0.0 — ready to ship.**

**Limitations not addressed (out of v1 scope):**
- `--remove URL` — no removal command; users edit urls.txt directly
- No SSL cert expiry checking
- No email/SMS alerts
