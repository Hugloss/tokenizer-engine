#!/bin/sh
set -eu
cd "$(dirname "$0")"
for seed in 0 17 123; do
    export PYTHONHASHSEED="$seed"
    echo "Hash seed: $seed"
    for script in verify_admission.py verify_lexical.py verify_frequency.py verify_components.py; do
        taskset -c "${SEM_CPUSET:-0,1}" python "$script"
    done
    taskset -c "${SEM_CPUSET:-0,1}" python -m unittest discover -p 'test_*.py'
done
