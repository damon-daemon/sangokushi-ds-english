#!/bin/bash
# drag.sh X1 Y1 X2 Y2 [WAIT] : slide on the bottom DS screen
R=$(cd "$(dirname "$0")/../.." && pwd); . $R/work/emu$EMU/env
XD=$D $R/.venv/bin/python $R/tools/emu/xdrive.py drag $(( 106 + $1 * 588 / 256 )) $(( 459 + $2 * 441 / 192 )) $(( 106 + $3 * 588 / 256 )) $(( 459 + $4 * 441 / 192 )); sleep ${5:-1}
