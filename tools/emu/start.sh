#!/bin/bash
# start.sh ROM : melonDS in its own headless sway (never the user's desktop). State in work/emu/env. End with stop.sh. EMU=2 before any emu script = a second, separate session (work/emu2).
R=$(cd "$(dirname "$0")/../.." && pwd); H=$R/work/emu$EMU; mkdir -p $H; ROM=$(realpath "$1")
[ -s $H/sway.pid ] && kill -0 $(cat $H/sway.pid) 2>/dev/null && { echo "already running: stop.sh first"; exit 1; }
export XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}
cat > $H/sway.conf <<C
output HEADLESS-1 mode 800x900 position 0 0
default_border none
xwayland enable
exec sh -c 'echo "D=\$DISPLAY W=\$WAYLAND_DISPLAY S=\$SWAYSOCK" > $H/env'
C
rm -f $H/env
setsid env -u DISPLAY -u WAYLAND_DISPLAY -u SWAYSOCK -u HYPRLAND_INSTANCE_SIGNATURE WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 WLR_RENDERER=pixman sway -c $H/sway.conf > $H/sway.log 2>&1 &
echo $! > $H/sway.pid
for i in $(seq 40); do sleep 0.25; [ -s $H/env ] && break; done
. $H/env
setsid env -u WAYLAND_DISPLAY DISPLAY=$D flatpak run --user --filesystem="$R" --nosocket=wayland --socket=x11 --env=QT_QPA_PLATFORM=xcb net.kuribo64.melonDS "$ROM" > $H/melon.log 2>&1 &
sleep ${2:-12}; cat $H/env
