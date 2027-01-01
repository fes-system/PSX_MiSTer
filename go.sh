#!/bin/bash
# claude: go.sh PKGDIR: queue the pad test. No --joined-kits: that would include E96 (192.168.10.160), which is Deano's own.
W=$(cd "$(dirname "$0")" && pwd); export DE25_RUN_DIR=$W/runs/$(date +%H%M%S); mkdir -p "$DE25_RUN_DIR/logs"; echo "$DE25_RUN_DIR" > "$W/runs/now"
~/lander-hilq/de25_pool.py --owner claude-psx-pad --needs-video network --wait --wait-timeout 28800 --run -- "$W/child.sh" "$1" > "$DE25_RUN_DIR/logs/pool.log" 2>&1
echo "END rc=$? kit=$(cat "$DE25_RUN_DIR/claimed-kit" 2>/dev/null) verdict=$(cat "$DE25_RUN_DIR/verdict" 2>/dev/null) run=$DE25_RUN_DIR" >> "$DE25_RUN_DIR/logs/pool.log"
