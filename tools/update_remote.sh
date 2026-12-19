#!/bin/bash
# Runs on the Pi. Unpacks the new version, tests it, and restarts the app.
# If a test fails, the previous version is put back.
set -u
cd ~/Documents/Health-Companion || exit 1
backup=~/hc-backup-$(date +%Y%m%d-%H%M%S).tar.gz
tar --exclude=__pycache__ -czf "$backup" assistant tools || { echo "Could not back up. Nothing changed."; exit 1; }
echo "Previous version saved: $backup"
# Files move between versions, so the old folders are set aside instead of written over.
aside=~/hc-old-$(date +%Y%m%d-%H%M%S)
mkdir "$aside" && mv assistant tools "$aside"/ || { echo "Could not set the old version aside. Nothing changed."; exit 1; }
put_back() { mkdir "$aside/new"; mv assistant tools "$aside/new"/ 2>/dev/null; mv "$aside/assistant" "$aside/tools" .; }
tar -xzf ~/hc-update.tar.gz || { put_back; echo "Copy was damaged. Previous version kept."; exit 1; }

echo "Testing on the Pi..."
tests="assistant.tests.test_warm_up assistant.tests.test_types assistant.tests.test_guard assistant.tests.test_keyboard assistant.tests.test_care assistant.tests.test_profile assistant.tests.test_timer assistant.tests.test_window assistant.tests.test_advice assistant.tests.test_phrasing assistant.tests.test_mic assistant.tests.test_intro assistant.tests.test_exercise assistant.tests.test_startup assistant.tests.test_kvoice assistant.tests.test_language assistant.tests.test_kspeech assistant.tests.test_judge assistant.tests.test_koshur_cases assistant.tests.test_koshur assistant.tests.test_kashmir assistant.tests.test_core"
if ! QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1 nice backend/venv/bin/python -m unittest $tests > /tmp/update-tests.log 2>&1; then
    tail -20 /tmp/update-tests.log
    put_back
    echo "Tests failed. Previous version put back."
    exit 1
fi
tail -3 /tmp/update-tests.log

echo "Restarting the app..."
export XDG_RUNTIME_DIR=/run/user/$(id -u) WAYLAND_DISPLAY=wayland-0 DISPLAY=:0 PYTHONDONTWRITEBYTECODE=1
pkill -f "[a]ssistant.app"
sleep 1
PYTHONUNBUFFERED=1 nohup backend/venv/bin/python -m assistant.app --fullscreen > /tmp/app.out 2>&1 < /dev/null &
sleep 30
if pgrep -f "[a]ssistant.app" > /dev/null; then
    echo "DONE. The new version is on the screen."
else
    tail -20 /tmp/app.out
    echo "The app did not start. Send this output for help."
    exit 1
fi
sync
