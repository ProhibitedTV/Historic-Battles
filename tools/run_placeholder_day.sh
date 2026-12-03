#!/usr/bin/env bash
set -euo pipefail

run_id=${1:?Supply a run ID}
revision=${2:?Supply the commissioned revision}
mode=${3:?Supply plan or launch}
if [[ ! $run_id =~ ^[a-z0-9][a-z0-9-]{0,70}$ || ! $revision =~ ^[a-f0-9]{40}$ ]]; then
    echo "Invalid job ID or exact revision" >&2
    exit 2
fi
worktree=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
if [[ -f "$worktree/.git" ]]; then
    pointer=$(head -n 1 "$worktree/.git")
    pointer=${pointer%$'\r'}
    gitdir=${pointer#gitdir: }
    if [[ $gitdir =~ ^[A-Za-z]:[/\\] ]]; then
        # Linux Git cannot follow a drive-letter gitfile from a Windows worktree.
        export GIT_DIR="$(wslpath -u "$gitdir")"
        export GIT_WORK_TREE="$worktree"
    fi
fi
job="$worktree/output/day-runs/$run_id"
mkdir -p -- "$job/scratch"
args=(--run-id "$run_id" --revision "$revision" --scratch "$job/scratch")
if [[ -n ${4:-} ]]; then args+=(--landscape "$4"); fi
case "$mode" in
    plan) ;;
    launch) args+=(--launch --idle-confirmed) ;;
    *) echo "Expected plan or launch" >&2; exit 2 ;;
esac
echo "Log: $job/$mode.log"
cd -- "$worktree"
/home/anubis/historic-battles-gis/bin/python -u tools/placeholder_day.py "${args[@]}" 2>&1 | tee -a "$job/$mode.log"
