#!/usr/bin/env python3
"""
sitedown — Local website availability checker

Checks a list of URLs on demand or on a schedule, logs status codes and
response times to a plain text file, and sends a desktop notification
when something goes down.

Usage:
    sitedown                       # check all configured URLs once
    sitedown --watch               # check every 60 seconds (default)
    sitedown --watch 30            # check every 30 seconds
    sitedown --add https://...     # add a URL to the watch list
    sitedown --list                # show configured URLs and last status
    sitedown --log                 # show recent log entries

Config: ~/.config/sitedown/urls.txt  (one URL per line)
Log:    ~/.local/share/sitedown/log.txt

Exit codes: 0 = all up, 1 = one or more down (useful for scripts/CI)
"""

import sys
import time
import json
import socket
import pathlib
import argparse
import datetime
import subprocess
import urllib.request
import urllib.error

CONFIG_DIR = pathlib.Path.home() / ".config" / "sitedown"
DATA_DIR = pathlib.Path.home() / ".local" / "share" / "sitedown"
URLS_FILE = CONFIG_DIR / "urls.txt"
LOG_FILE = DATA_DIR / "log.txt"
STATUS_FILE = DATA_DIR / "status.json"

TIMEOUT = 10
USER_AGENT = "sitedown/0.1 (availability checker)"

_ERROR_LABELS = {
    "dns": "DNS failure",
    "timeout": "timed out",
    "connection": "connection error",
}


def setup_dirs():
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not URLS_FILE.exists():
        URLS_FILE.write_text("# Add URLs to monitor, one per line\n# Example: https://example.com\n")


def load_urls():
    if not URLS_FILE.exists():
        return []
    lines = URLS_FILE.read_text().splitlines()
    return [l.strip() for l in lines if l.strip() and not l.startswith("#")]


def add_url(url):
    setup_dirs()
    existing = load_urls()
    if url in existing:
        print(f"Already watching: {url}")
        return
    with open(URLS_FILE, "a") as f:
        f.write(f"{url}\n")
    print(f"Added: {url}")


def check_url(url):
    start = time.monotonic()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            elapsed = time.monotonic() - start
            return {"url": url, "status": resp.status, "ms": int(elapsed * 1000),
                    "ok": True, "error_type": None}
    except urllib.error.HTTPError as e:
        elapsed = time.monotonic() - start
        return {"url": url, "status": e.code, "ms": int(elapsed * 1000),
                "ok": e.code < 500, "error_type": "http"}
    except urllib.error.URLError as e:
        elapsed = time.monotonic() - start
        reason = e.reason
        if isinstance(reason, socket.gaierror):
            error_type = "dns"
        elif isinstance(reason, (socket.timeout, TimeoutError)):
            error_type = "timeout"
        else:
            error_type = "connection"
        return {"url": url, "status": 0, "ms": int(elapsed * 1000),
                "ok": False, "error_type": error_type, "error": str(reason)}
    except socket.timeout:
        elapsed = time.monotonic() - start
        return {"url": url, "status": 0, "ms": int(elapsed * 1000),
                "ok": False, "error_type": "timeout", "error": "timed out"}
    except OSError as e:
        elapsed = time.monotonic() - start
        return {"url": url, "status": 0, "ms": int(elapsed * 1000),
                "ok": False, "error_type": "connection", "error": str(e)}


def _failure_label(result):
    etype = result.get("error_type")
    if etype in _ERROR_LABELS:
        return _ERROR_LABELS[etype]
    status = result.get("status")
    return f"HTTP {status}" if status else "unknown error"


def log_result(result):
    setup_dirs()
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    status = result["status"] or "ERR"
    ms = result["ms"]
    ok_str = "UP" if result["ok"] else "DOWN"
    line = f"{now}  {ok_str:4}  {status:3}  {ms:5}ms  {result['url']}"
    if not result["ok"]:
        line += f"  ({_failure_label(result)})"
    with open(LOG_FILE, "a") as f:
        f.write(line + "\n")


def load_status():
    if not STATUS_FILE.exists():
        return {}
    try:
        return json.loads(STATUS_FILE.read_text())
    except (json.JSONDecodeError, OSError):
        return {}


def save_status(status_map):
    setup_dirs()
    STATUS_FILE.write_text(json.dumps(status_map, indent=2))


def notify(title, body):
    try:
        subprocess.run(["notify-send", "-u", "critical", title, body],
                       capture_output=True, timeout=5)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass


def run_checks(urls, quiet=False):
    if not urls:
        print("No URLs configured. Add one with: sitedown --add https://example.com")
        return {}

    prev_status = load_status()
    new_status = {}

    for url in urls:
        result = check_url(url)
        log_result(result)

        was_up = prev_status.get(url, {}).get("ok", True)
        is_up = result["ok"]

        state = "UP" if is_up else "DOWN"
        ms = result["ms"]
        code = result["status"] or "ERR"

        if not quiet:
            label = f"  ({_failure_label(result)})" if not is_up else ""
            print(f"  {state:4}  {code:3}  {ms:5}ms  {url}{label}")

        if was_up and not is_up:
            notify("sitedown: Site is DOWN",
                   f"{url}\n{_failure_label(result)}")

        if not was_up and is_up:
            notify("sitedown: Site is back UP",
                   f"{url} is responding ({ms}ms)")

        new_status[url] = {"ok": is_up, "status": result["status"], "ms": ms,
                           "error_type": result.get("error_type"),
                           "ts": datetime.datetime.now().isoformat()}

    save_status(new_status)
    return new_status


def cmd_list(urls):
    if not urls:
        print("No URLs configured.")
        return
    status_map = load_status()
    print(f"{'URL':<45} {'STATE':6} {'CODE':5} {'LATENCY':8} {'LAST CHECKED'}")
    print("-" * 80)
    for url in urls:
        s = status_map.get(url, {})
        state = ("UP" if s.get("ok") else "DOWN") if s else "?"
        code = str(s.get("status") or "?")
        ms = f"{s['ms']}ms" if s.get("ms") is not None else "?"
        ts = s.get("ts", "never")[:16] if s else "never"
        print(f"{url:<45} {state:<6} {code:<5} {ms:<8} {ts}")


def cmd_log(n=20):
    if not LOG_FILE.exists():
        print("No log yet.")
        return
    lines = LOG_FILE.read_text().splitlines()
    for line in lines[-n:]:
        print(line)


def main():
    parser = argparse.ArgumentParser(
        description="Check website availability and notify when sites go down.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--add", metavar="URL", help="Add a URL to monitor")
    parser.add_argument("--list", action="store_true", help="Show configured URLs and status")
    parser.add_argument("--log", action="store_true", help="Show recent log entries")
    parser.add_argument("--watch", metavar="SECONDS", nargs="?", const=60, type=int,
                        help="Check repeatedly (default: every 60s)")
    parser.add_argument("--quiet", action="store_true", help="Suppress per-check output")
    args = parser.parse_args()

    setup_dirs()

    if args.add:
        add_url(args.add)
        return

    urls = load_urls()

    if args.list:
        cmd_list(urls)
        return

    if args.log:
        cmd_log()
        return

    if args.watch is not None:
        interval = args.watch
        print(f"Watching {len(urls)} URL(s) every {interval}s. Ctrl-C to stop.")
        try:
            while True:
                if not args.quiet:
                    print(f"\n[{datetime.datetime.now().strftime('%H:%M:%S')}]")
                run_checks(urls, quiet=args.quiet)
                time.sleep(interval)
        except KeyboardInterrupt:
            print("\nStopped.")
    else:
        status_map = run_checks(urls, quiet=args.quiet)
        if status_map and any(not v["ok"] for v in status_map.values()):
            sys.exit(1)


if __name__ == "__main__":
    main()
