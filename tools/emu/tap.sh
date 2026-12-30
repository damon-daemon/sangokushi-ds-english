#!/bin/bash
# tap.sh X Y [WAIT] : touch the bottom DS screen (0-255, 0-191) in the headless session
R=$(cd "$(dirname "$0")/../.." && pwd); . $R/work/emu$EMU/env
XD=$D $R/.venv/bin/python $R/tools/emu/xdrive.py click $(( 106 + $1 * 588 / 256 )) $(( 459 + $2 * 441 / 192 )); sleep ${3:-1}
