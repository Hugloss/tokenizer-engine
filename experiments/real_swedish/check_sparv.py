"""Optional no-network smoke test using only authored Swedish input strings."""
import argparse
from collections import Counter
import json
from types import SimpleNamespace

from sparv_teacher import load_sparv, observe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory")
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--runtime-sha256", help="Separate verified Sparv runtime identity (required for v1)")
    args = parser.parse_args()
    analyze = load_sparv(args.directory, manifest_sha256=args.manifest_sha256,
                         runtime_sha256=args.runtime_sha256)
    examples = ("blåbärssoppa", "husbil", "solros", "månrobot", "trädgård", "qzxqzx")
    rows = [observe(SimpleNamespace(source_id=str(i), surface=s), analyze)
            for i, s in enumerate(examples)]
    if (rows[0].gaps != (7,) or rows[0].byte_offsets != (9,)
            or rows[1].gaps != (3,) or rows[-1].status != "no_analysis"
            or not any(len(r.alternatives) > 1 for r in rows)):
        raise ValueError("unexpected teacher behavior on authored controls")
    print(json.dumps({"examples": len(rows), "statuses": Counter(o.status for o in rows),
                      "multiple_analyses": sum(len(o.alternatives) > 1 for o in rows),
                      "lexicon_hits": sum(o.full_lookup for o in rows)}))


if __name__ == "__main__":
    main()
