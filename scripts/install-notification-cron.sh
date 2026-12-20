#!/bin/sh
set -eu
root=/home/aiheseurain/aiheseurain
marker='# aiheseurain-notification-worker'
# Preserve all unrelated entries. The worker does nothing until configured.
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
if ! crontab -l > "$tmp" 2>"$tmp.err"; then
  if grep -qi 'no crontab' "$tmp.err"; then
    : > "$tmp"
  else
    cat "$tmp.err" >&2
    rm -f "$tmp.err"
    exit 1
  fi
fi
rm -f "$tmp.err"
sed -i "/# aiheseurain-notification-worker$/d" "$tmp"
printf '%s\n' "* * * * * test ! -f $root/notifications.local.json || python3 $root/scripts/send_notifications.py --database $root/data/database.sqlite3 --config $root/notifications.local.json >> $root/data/notification-worker.log 2>&1 $marker" >> "$tmp"
crontab "$tmp"
