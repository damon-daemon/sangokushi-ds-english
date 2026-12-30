#!/bin/bash
# keys.sh OUT.png KEY... : A B X Y L R Start Select Up Down Left Right, or a number = wait seconds; then a raw screenshot
R=$(cd "$(dirname "$0")/../.." && pwd); . $R/work/emu$EMU/env; export WAYLAND_DISPLAY=$W; O=$1; shift
declare -A M=([A]=x [B]=z [X]=s [Y]=a [L]=q [R]=w [Start]=Return [Select]=BackSpace)
for k in "$@"; do
  if [[ $k =~ ^[0-9.]+$ ]]; then sleep $k; else k=${M[$k]:-$k}; XD=$D $R/.venv/bin/python $R/tools/emu/xdrive.py key $k; sleep 0.6; fi
done
export WAYLAND_DISPLAY=$W; timeout 10 grim $O
