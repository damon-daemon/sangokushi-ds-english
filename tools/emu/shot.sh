#!/bin/bash
# shot.sh OUT.png : raw 800x900 screenshot of the headless session (then sheet.py)
R=$(cd "$(dirname "$0")/../.." && pwd); . $R/work/emu$EMU/env; WAYLAND_DISPLAY=$W timeout 10 grim $1
