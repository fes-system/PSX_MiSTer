#!/bin/bash
# claude: one claimed lab kit for the PSX pad test; only under a de25_pool claim
W=$(cd "$(dirname "$0")" && pwd); [ "${DE25_POOL_HELD:-}" = 1 ] && [ -n "${DE25_RUN_DIR:-}" ] || { echo "no pool claim"; exit 3; }
case "${DE25_SERIAL:?}" in TRWU8J8G) KIT=D25;; TRWU8CBL) KIT=CBL;; *) echo "not using kit $DE25_SERIAL; handing it back untouched"; echo NOTSTARTED > "$DE25_RUN_DIR/verdict"; exit 3;; esac
echo "$DE25_SERIAL" > "$DE25_RUN_DIR/claimed-kit"
exec "$W/runner.sh" "$KIT" main "$(git -C "$W/wt" rev-parse HEAD)" "$1" "$DE25_RUN_DIR"
