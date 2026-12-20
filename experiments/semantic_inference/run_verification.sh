#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONPATH="$(pwd)/../../src${PYTHONPATH:+:$PYTHONPATH}"
taskset -c "${SEM_CPUSET:-0,1}" python -c 'import os; raise SystemExit(0 if len(os.sched_getaffinity(0)) == 2 else "exactly two CPUs required")'
for seed in 0 17 123; do
    export PYTHONHASHSEED="$seed"
    echo "Hash seed: $seed"
    for script in verify_admission.py verify_lexical.py verify_frequency.py verify_components.py; do
        taskset -c "${SEM_CPUSET:-0,1}" python "$script"
    done
    taskset -c "${SEM_CPUSET:-0,1}" python -m unittest discover -p 'test_*.py'
done
