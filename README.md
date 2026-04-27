# sitedown

Check if your websites are up. Get a desktop notification when they go down.

**One sentence:** `sitedown` pings a list of URLs you care about and alerts you when one stops responding.

---

## Install

```bash
chmod +x tools/sitedown/sitedown.py
ln -s "$PWD/tools/sitedown/sitedown.py" ~/.local/bin/sitedown
```

Requires `notify-send` for desktop notifications (standard on most Linux desktops). On macOS, notifications are skipped gracefully.

---

## Usage

```bash
# Add URLs to monitor
sitedown --add https://example.com
sitedown --add https://myapp.fly.dev

# Check them all once
sitedown

# Check every 5 minutes (stay in terminal)
sitedown --watch 300

# See current status
sitedown --list

# Tail recent log
sitedown --log
```

---

## How it works

- Config lives in `~/.config/sitedown/urls.txt` (one URL per line, `#` for comments)
- Log goes to `~/.local/share/sitedown/log.txt`
- Status (last known up/down per URL) is tracked in `~/.local/share/sitedown/status.json`
- Notifications fire on **state change** only: down→alert, back up→recovery notice
- Timeout: 10 seconds per URL
- No daemon, no background process unless you use `--watch`

---

## Limitations

- No SSL certificate expiry checking
- No email/SMS alerts — desktop notification only
- `--watch` mode holds the terminal; use cron or a systemd timer for unattended monitoring
- No retries on failure — a single timeout counts as down

---

## Earn model

Free. No account, no API key, no phone home.
