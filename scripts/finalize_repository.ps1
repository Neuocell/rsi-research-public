# Run outside a read-only .git sandbox after reviewing the delivered files.
# Explicit path staging prevents accidental inclusion of root audit scratch files.
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
function Check-Exit { if ($LASTEXITCODE -ne 0) { throw "Command failed with exit code $LASTEXITCODE" } }
if (Test-Path -LiteralPath '.git/HEAD.lock') { throw 'A failed initialization left .git/HEAD.lock. Inspect the lock and Git process state before repairing it; this script will not delete Git locks.' }
git init -b main
Check-Exit
git check-ignore .env.local
Check-Exit
python scripts/expctl.py build-tables
Check-Exit
python scripts/expctl.py verify
Check-Exit
python -m unittest discover -s tests -v
Check-Exit
function Check-Staged {
    python -c "import pathlib,sys; sys.path.insert(0,'scripts'); import expctl; print('Staged files scanned:',expctl.scan(pathlib.Path.cwd(),staged=True))"
    Check-Exit
}
git add -- AGENTS.md GEMINI.md .gitignore .env.example configs scripts tests
Check-Exit
Check-Staged
git commit -m 'chore: initialize RSI-research governance, expctl, provider tools, and protocols'
Check-Exit
git add -- experiments results/experiments_index.csv results/experiments_index.json results/summary_overview.md 'results/track_*' docs/evidence
Check-Exit
Check-Staged
git commit -m 'data: import 105 RRSI experiment registry and build track-isolated result tables'
Check-Exit
git add -- README.md docs results/benchmarks
Check-Exit
Check-Staged
git commit -m 'docs: add timeline, research findings, API provider benchmark, and archived reports'
Check-Exit
git log -3 --oneline
git status --short
