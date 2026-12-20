"""Run all ten WORD010/SEM004 diagnostics; emit JSON and fail on any failure."""
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
SCRIPTS = tuple("sem004_" + name + "_diagnostic.py" for name in (
    "recursive", "packed", "frequency", "learned", "context",
    "fusion", "semantic", "competing", "window", "directional",
))


def main():
    env = dict(os.environ)
    env.pop("PYTHONOPTIMIZE", None)
    env["PYTHONHASHSEED"] = "0"
    env["PYTHONIOENCODING"] = "utf-8"
    revision = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
        text=True, check=True, timeout=10,
    ).stdout.strip()
    dirty = bool(subprocess.run(
        ["git", "status", "--porcelain"], cwd=ROOT, capture_output=True,
        text=True, check=True, timeout=10,
    ).stdout.strip())
    results = []
    for script in SCRIPTS:
        try:
            run = subprocess.run(
                [sys.executable, "-B", str(ROOT / script)], cwd=ROOT,
                env=env, capture_output=True, encoding="utf-8",
                errors="replace", timeout=60,
            )
            results.append(dict(script=script, returncode=run.returncode,
                                stdout=run.stdout, stderr=run.stderr))
        except subprocess.TimeoutExpired as exc:
            def decode(value):
                return value.decode("utf-8", "replace") if isinstance(value, bytes) else value or ""
            results.append(dict(script=script, returncode=None, timeout=True,
                                stdout=decode(exc.stdout), stderr=decode(exc.stderr)))
        except OSError as exc:
            results.append(dict(script=script, returncode=None, error=str(exc)))
    print(json.dumps(dict(revision=revision, dirty=dirty, python=sys.version,
                          results=results), ensure_ascii=True, indent=2))
    return int(any(r["returncode"] != 0 for r in results))


if __name__ == "__main__":
    sys.exit(main())
