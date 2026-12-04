#!/bin/sh
set -eu

stop_children() {
  trap - INT TERM EXIT
  for child_pid in "${WEBSITE_PID:-}" "${BACKOFFICE_PID:-}"; do
    if [ -n "$child_pid" ]; then
      kill "$child_pid" 2>/dev/null || true
    fi
  done
  for child_pid in "${WEBSITE_PID:-}" "${BACKOFFICE_PID:-}"; do
    if [ -n "$child_pid" ]; then
      wait "$child_pid" 2>/dev/null || true
    fi
  done
}

trap stop_children INT TERM EXIT

cd /app/website
./node_modules/.bin/next dev -p 3000 --hostname 0.0.0.0 &
WEBSITE_PID=$!

cd /app/backoffice
./node_modules/.bin/next dev -p 3001 --hostname 0.0.0.0 &
BACKOFFICE_PID=$!

# Keep the container alive while both apps run. If either exits, return its
# status after stopping its sibling so Compose can report/restart the service.
while kill -0 "$WEBSITE_PID" 2>/dev/null && kill -0 "$BACKOFFICE_PID" 2>/dev/null; do
  sleep 1
done

if ! kill -0 "$WEBSITE_PID" 2>/dev/null; then
  wait "$WEBSITE_PID" || status=$?
else
  wait "$BACKOFFICE_PID" || status=$?
fi

exit "${status:-1}"