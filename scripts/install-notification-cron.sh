#!/bin/sh
set -eu
root=/home/aiheseurain/aiheseurain
config_dir="$root/config"
config_file="$config_dir/notifications.local.json"
legacy_config="$root/notifications.local.json"
marker='# aiheseurain-notification-worker'

# Keep existing installations working when moving the private file.
mkdir -p "$config_dir"
if [ -f "$legacy_config" ] && [ ! -e "$config_file" ]; then
  mv "$legacy_config" "$config_file"
fi
if [ -f "$config_file" ]; then
  chmod 600 "$config_file"
fi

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
printf '%s\n' "* * * * * test ! -f $config_file || (python3 $root/scripts/notification_events.py --database $root/data/database.sqlite3 --feeds $root/public/feeds --data $root/data-repository && python3 $root/scripts/send_notifications.py --database $root/data/database.sqlite3 --config $config_file) >> $root/data/notification-worker.log 2>&1 $marker" >> "$tmp"
crontab "$tmp"
