#!/bin/sh
# cobalt is the launcher that ships with org.chromium.Chromium.BaseApp: it reads
# /app/etc/cobalt.ini, starts zypak so Chromium's sandbox becomes the Flatpak
# sandbox, and execs the browser. The payload itself is the .deb's.
exec cobalt "$@"
