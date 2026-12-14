"""Print only safe *schema statistics* of source-pinned public SweWiC data.

This diagnostic deliberately never prints original sentence text, focus
strings, complete examples, or annotation metadata from the publisher ZIP.
"""

from collections import Counter
import hashlib
import io
import json
import unicodedata
import zipfile

from experiments.swewic_evaluation.inspect_publisher_zip import (
    acquire_public_zip, ZIP_SHA256, MEMBERS,
)


def main():
    raw = acquire_public_zip()
    if hashlib.sha256(raw).hexdigest() != ZIP_SHA256:
        raise ValueError("unexpected source ZIP")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        for split, name in MEMBERS.items():
            original = archive.read(name)
            counts = Counter()
            field_types = Counter()
            focus_types = Counter()
            not_nfkc = Counter()
            invalid_pos = Counter()
            for line in original.splitlines():
                rec = json.loads(line.decode("utf-8", "strict"))
                label = rec.get("label")
                counts[(type(label).__name__, repr(label)[:35])] += 1
                field_types.update(rec.keys())
                for side in ("first", "second"):
                    focus = rec.get(side)
                    if isinstance(focus, dict):
                        focus_types.update((side + "." + k + ":" + type(v).__name__
                                            for k, v in focus.items()))
                        context = focus.get("context")
                        if isinstance(context, str) and not unicodedata.is_normalized("NFKC", context):
                            not_nfkc[side] += 1
                        obj = focus.get("word")
                        if isinstance(obj, dict):
                            for key, value in obj.items():
                                focus_types[side + ".word." + key + ":" +
                                            type(value).__name__] += 1
                            location = obj.get("location")
                            if isinstance(location, dict):
                                for key, value in location.items():
                                    focus_types[side + ".word.location." + key + ":" +
                                                type(value).__name__] += 1
                            if isinstance(context, str) and all(
                                    type(obj.get(k)) is int for k in ("start", "stop")):
                                start, stop = obj["start"], obj["stop"]
                                if not 0 <= start < stop <= len(context):
                                    invalid_pos[side] += 1
            print("OBSERVED_SCHEMA_JSON=" + json.dumps({
                "split": split, "source_sha256": hashlib.sha256(original).hexdigest(),
                "rows": sum(counts.values()), "label_types_and_values": [
                    {"type": k[0], "repr": k[1], "count": n}
                    for k, n in sorted(counts.items())
                ], "top_level_keys": dict(field_types),
                "focus_key_types": dict(focus_types),
                "not_NFKC_contexts": dict(not_nfkc),
                "offset_range_outside_original": dict(invalid_pos),
            }, sort_keys=True))


if __name__ == "__main__":
    main()
