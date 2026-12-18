#!/bin/sh
# Runs inside the "backup" container of docker-compose.prod.yml.
# Once a day, after 02:00 server time (UTC), it saves the database and the
# uploaded doctor photos into /backups (the backups/ folder next to
# docker-compose.prod.yml on the server). It checks every 10 minutes, so a
# restart or an update never skips a day and never backs up a half-started
# database. Only this script's own older copies are cleared, after KEEP_DAYS.
set -u
KEEP_DAYS="${KEEP_DAYS:-14}"
BACKUP_HOUR="${BACKUP_HOUR:-2}"

ready() {  # the website has created its tables
  psql -tAc "select 1 from information_schema.tables where table_name = 'users'" 2>/dev/null | grep -q 1
}

while true; do
  day=$(date +%F)
  hour=$(date +%H | sed 's/^0//')
  if [ ! -f "/backups/db-$day.dump" ] && [ "${hour:-0}" -ge "$BACKUP_HOUR" ] && ready; then
    if pg_dump -Fc -f "/backups/db-$day.dump.part" && mv "/backups/db-$day.dump.part" "/backups/db-$day.dump" \
       && tar -czf "/backups/photos-$day.tar.gz" -C /uploads . ; then
      echo "backup $day done ($(du -h "/backups/db-$day.dump" | cut -f1))"
    else
      rm -f "/backups/db-$day.dump.part"
      echo "backup $day FAILED, trying again in 10 minutes"
    fi
    find /backups -maxdepth 1 -type f \( -name 'db-*.dump' -o -name 'photos-*.tar.gz' \) -mtime +"$KEEP_DAYS" -delete
  fi
  sleep 600
done
