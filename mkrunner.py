"""claude: make runner.sh from the head's own hil-de25-core.sh. Claim, identity, baseline and restore checks stay; the kit keeps
its own software (nothing is installed) and measure.py replaces the smoke. Method from claude-megacd-black-20270101/mkrunner.py."""
from pathlib import Path
W = Path(__file__).resolve().parent
s = (W / "wt/scripts/powerboat/hil-de25-core.sh").read_text()
def one(t): assert s.count(t) == 1, (s.count(t), t)
def sub(a, b):
    global s; one(a); s = s.replace(a, b)
def cut(start, end, new):
    global s; one(start); i = s.index(start); j = s.index(end, i); s = s[:i] + new + s[j:]
sub('POLICY_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)', f'POLICY_DIR={W}/wt/scripts/powerboat  # claude: run-local copy')
sub('ROOT=/home/deano/codex-jobs/de25-kit-parity-p3-20261116', f'ROOT={W}  # claude: own checkout')
cut('# A head builds only against a base', '# Verify every exact sealed package', '''# claude: test on the software the kit already has
SW_BUNDLE_ID=$(python3 -c 'import json,sys;b=json.load(open(sys.argv[1]));assert b["kit_sw_source_commit"]==sys.argv[2];print(b["kit_sw"])' "$BASE" "$SW_HEAD") || { echo NOTSTARTED > "$D/verdict"; echo "kit software is not $SW_HEAD"; exit 3; }
''')
cut('# Preflight the disk fixtures and prepare', 'if [ "${DE25_POOL_HELD:-0}" = 1 ]; then', f'HIL_GAMES={W}/in/games  # claude: staged beforehand\n')
cut('if ! (cd "$FES_SOURCE/sources/FogCast" && GOFLAGS=\'-mod=readonly -buildvcs=false\' timeout 900 go build', 'PRIVATE_API=', f'cp {W}/bin/fogcast-api {W}/bin/fogcast "$SWAP_HOME/bin/"\n')
cut('if ! (cd "$FES_SOURCE/scripts" && python3 -c', 'HIL_GAMES="$HIL_GAMES" FOGCAST', 'mkdir -p "$BUNDLED"\n')
cut('MUTATED=1\n(cd', '# MENU is a volatile', '''MUTATED=1
if software_settled "$SW_BUNDLE_ID" "$D/out/software-status-before.json"; then SW_READY=1; else fail "kit is not settled on its recorded software"; echo FAIL > "$D/verdict"; fi
''')
cut('ALL_PASS=1\nfor i in', 'PASS=$ALL_PASS', f'''ALL_PASS=1
if [ "$SW_READY" = 1 ]; then
  C_KIT="$KIT" C_FOGCAST="$PRIVATE_FOGCAST" timeout --kill-after=20s 900 python3 {W}/measure.py "$D/out/pad" "http://$API" "${{PKGS[0]}}" >"$D/logs/measure.log" 2>&1 || {{ ALL_PASS=0; fail "pad test failed"; }}
else ALL_PASS=0; fi
''')
cut('(cd "$FES_SOURCE/sources/FogCast" && GOFLAGS=-mod=readonly timeout 900 "${SOFTWARE_CLI[@]}" --action activate --candidate "$BASE_SW"', 'if ! wait_for_bundle "$BASE_SW"', '# claude: the software never changed, so nothing to reactivate\n')
(W / "runner.sh").write_text(s); (W / "runner.sh").chmod(0o755)
