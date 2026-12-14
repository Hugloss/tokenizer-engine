"""EXP050 original authored mathematical fixtures, never publisher gold."""
from experiments.real_swedish.preflight import ReviewedWord


def authored_fixture(name: str) -> tuple[ReviewedWord, ...]:
    """Two frozen 360-row cohorts: isolated pairs or a giant 240-word chain."""
    if type(name) is not str or name not in ("isolated_pairs", "giant_chain"):
        raise ValueError("unknown predeclared fixture")
    rows = []
    for i in range(240):
        left = f"ka{i:04d}xy"
        right = f"be{i:04d}ry"
        roots = ((f"pair{i:04d}:left", f"pair{i:04d}:right")
                 if name == "isolated_pairs" else
                 (f"chain{i:04d}", f"chain{i+1:04d}"))
        rows.append(ReviewedWord(
            f"{name}-compound-{i:04d}",
            left + right, roots, (len(left),), "compound",
        ))
    for i in range(120):
        rows.append(ReviewedWord(
            f"{name}-root-{i:04d}", f"root{i:04d}xx",
            (f"control{i:04d}",), (), "root",
        ))
    return tuple(rows)
