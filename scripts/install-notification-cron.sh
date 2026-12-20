#!/bin/sh
set -eu
root=/home/aiheseurain/aiheseurain
marker='# aiheseurain-notification-worker'
# Preserve all unrelated entries. The worker does nothing until configured.
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
crontab -l > "$tmp" 2>/dev/null || {
  echo "Cannot read existing crontab; install the notification cron entry manually." >&2
  exit 1
}
sed -i "/# aiheseurain-notification-worker$/d" "$tmp"
printf '%s\n' "* * * * * test ! -f $root/notifications.local.json || python3 $root/scripts/send_notifications.py --database $root/data/database.sqlite3 --config $root/notifications.local.json >> $root/data/notification-worker.log 2>&1 $marker" >> "$tmp"
crontab "$tmp"
