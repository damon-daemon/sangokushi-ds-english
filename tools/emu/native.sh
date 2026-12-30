#!/bin/bash
# native.sh OUT.png : exact 256x384 screenshot of both DS screens (window shrunk to 2x for the shot, then set back)
R=$(cd "$(dirname "$0")/../.." && pwd); . $R/work/emu$EMU/env; export WAYLAND_DISPLAY=$W SWAYSOCK=$S
swaymsg -q output HEADLESS-1 mode 512x786; sleep 0.7; timeout 10 grim $1.tmp.png; swaymsg -q output HEADLESS-1 mode 800x900; sleep 0.5
$R/.venv/bin/python -c "import sys; from PIL import Image; i = Image.open(sys.argv[1]).convert('RGB'); print(i.size); i.crop((0, 18, 512, 786)).resize((256, 384), 0).save(sys.argv[2])" $1.tmp.png $1; rm $1.tmp.png
