#!/bin/bash
H=$(cd "$(dirname "$0")/../.." && pwd)/work/emu$EMU; kill $(cat $H/sway.pid); rm -f $H/sway.pid
