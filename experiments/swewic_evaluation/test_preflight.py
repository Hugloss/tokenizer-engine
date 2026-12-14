"""WSD005: literal publisher-described JSONL schema and leakage guards.

All input sentences and scores below are synthetic authored fixtures, not
real SweWiC source rows or independently annotated Swedish semantics.
"""

from copy import deepcopy
import hashlib
import json
import unittest

from experiments.swewic_evaluation.source_preflight import (
    PUBLISHER_COUNTS, audit_splits, read_jsonl,
)


def focus(context, surface):
    i = context.index(surface)
    return {"context": context,
            "word": {"text": surface,
                     "location": {"start": i, "stop": i + len(surface)}}}


def pair(a="Åsa bilade till Europa.", b="Vi bilade ner.", *, label=True):
    return {"first": focus(a, "bilade"), "second": focus(b, "bilade"),
            "label": "same_sense" if label else "different_sense",
            "publisher_metadata": {"gold_lemma": "must-not-be-a-feature"}}


def read(split, rows):
    raw = b"".join((json.dumps(x, ensure_ascii=False) + "\n").encode("utf-8")
                   for x in rows)
    return read_jsonl(raw, split=split, expected_sha256=hashlib.sha256(raw).hexdigest(),
                      expected_count=len(rows))


class SourceSchemaTests(unittest.TestCase):
    def test_exact_unicode_and_byte_offsets_and_metadata_exclusion(self):
        item = pair()
        item["publisher_metadata"] = {
            "sense_id": "forbidden-oracle", "label": False, "private_note": "ignore"}
        obj = read("test", [item])
        self.assertEqual((obj.size, obj.positive, obj.negative), (1, 1, 0))
        first = obj.cases[0].first
        self.assertEqual(first.mention.surface, "bilade")
        self.assertEqual((first.mention.start, first.mention.end), (4, 10))
        self.assertEqual(first.byte_start, len("Åsa ".encode("utf-8")))
        self.assertEqual(first.byte_stop, len("Åsa bilade".encode("utf-8")))
        self.assertTrue(first.router_compatible)
        self.assertFalse(hasattr(obj.cases[0], "publisher_metadata"))
        self.assertEqual(obj.cases[0].case_id, "test:1")
        self.assertEqual(obj.nonrouter_occurrences, 0)

    def test_source_sha_rejects_changes_to_original_bytes(self):
        row = pair()
        raw = (json.dumps(row, ensure_ascii=False) + "\n").encode("utf-8")
        sha = hashlib.sha256(raw).hexdigest()
        with self.assertRaisesRegex(ValueError, "SHA256"):
            read_jsonl(raw + b"\n", split="dev", expected_sha256=sha)
        with self.assertRaises(ValueError):
            read_jsonl(raw, split="test", expected_sha256="bad")
        with self.assertRaises(ValueError):
            read_jsonl(raw, split="validation", expected_sha256=sha)

    def test_wrong_codepoint_offsets_and_surface_rejected(self):
        wrong = pair()
        wrong["first"]["word"]["location"]["start"] += 1
        with self.assertRaisesRegex(ValueError, "focus surface"):
            read("test", [wrong])
        bad = pair()
        bad["second"]["word"]["location"]["stop"] = 1_000_000
        with self.assertRaisesRegex(ValueError, "bounds"):
            read("test", [bad])
        bad = pair()
        bad["first"]["word"]["location"]["start"] = True
        with self.assertRaisesRegex(ValueError, "bounds"):
            read("test", [bad])

    def test_non_normalized_text_fails_instead_of_silent_offset_rewrite(self):
        row = pair()
        row["first"]["context"] = "A\u030asa bilade till Europa."
        row["first"]["word"] = focus(row["first"]["context"], "bilade")["word"]
        with self.assertRaisesRegex(ValueError, "NFKC"):
            read("test", [row])

    def test_non_word_aligned_focus_retained_and_marked_not_routable(self):
        row = pair()
        row["first"]["word"] = {
            "text": "ilad", "location": {"start": 5, "stop": 9}
        }
        loaded = read("train", [row])
        self.assertFalse(loaded.cases[0].first.router_compatible)
        self.assertEqual(loaded.nonrouter_occurrences, 1)
        self.assertEqual(loaded.cases[0].first.mention.surface, "ilad")

    def test_duplicated_json_keys_nan_and_invalid_utf8_rejected(self):
        for raw in (
            b'{"label":"same_sense","label":"different_sense","first":{},"second":{}}\n',
            b'{"label":NaN,"first":{},"second":{}}\n',
            b'\xff\n',
        ):
            with self.assertRaises(ValueError):
                read_jsonl(raw, split="test",
                           expected_sha256=hashlib.sha256(raw).hexdigest())

    def test_invalid_gold_and_oversized_input_rejected(self):
        for bad_label in (1, True, "same", None, "UNKNOWN"):
            row = pair()
            row["label"] = bad_label
            with self.assertRaisesRegex(ValueError, "label"):
                read("test", [row])
        raw = (json.dumps(pair(), ensure_ascii=False)+"\n").encode("utf-8")
        digest = hashlib.sha256(raw).hexdigest()
        with self.assertRaisesRegex(ValueError, "oversized"):
            read_jsonl(raw, split="test", expected_sha256=digest, max_bytes=8)
        with self.assertRaisesRegex(ValueError, "oversized"):
            read_jsonl(raw, split="test", expected_sha256=digest, max_line_bytes=8)
        with self.assertRaisesRegex(ValueError, "count"):
            read_jsonl(raw, split="test", expected_sha256=digest, expected_count=2)

    def test_split_balance_and_exact_pair_overlap_qualification(self):
        data = {
            "train": read("train", [pair("Vi bilade till Åbo.", "Vi bilade till Paris.",
                                         label=True)]),
            "dev": read("dev", [pair("Hon bilade upp golvet.", "Hen bilade i källaren.",
                                     label=False)]),
            "test": read("test", [pair("Åsa bilade till Europa.", "Vi bilade ner.",
                                       label=True)]),
        }
        expected = {"train": (1, 1), "dev": (1, 0), "test": (1, 1)}
        report = audit_splits(data, expected_counts=expected)
        self.assertEqual(report.rows, {"train": 1, "dev": 1, "test": 1})
        self.assertEqual(report.positives, {"train": 1, "dev": 0, "test": 1})
        self.assertEqual(report.exact_focus_overlap["train__test"], 1)
        self.assertEqual(report.nonrouter_occurrences["test"], 0)
        with self.assertRaisesRegex(ValueError, "balance"):
            audit_splits(data)
        duplicate = dict(data)
        duplicate["dev"] = read("dev", [pair("Vi bilade till Åbo.",
                                              "Vi bilade till Paris.", label=False)])
        with self.assertRaisesRegex(ValueError, "reuse"):
            audit_splits(duplicate, expected_counts=expected)
        flagged = audit_splits(duplicate, expected_counts=expected,
                               allow_known_overlap=True)
        self.assertEqual(flagged.exact_pair_overlap["train__dev"], 1)
        self.assertEqual(flagged.conflicting_shared_labels, 1)
        self.assertFalse(flagged.unrestricted_test_qualified)
        self.assertEqual(flagged.clean_test_case_ids, ("test:1",))
        with self.assertRaises(TypeError):
            flagged.exact_pair_overlap["x"] = 2
        with self.assertRaises(ValueError):
            audit_splits({"test": data["test"]}, expected_counts=expected)

    def test_symmetric_reversed_pair_detected_across_splits(self):
        first = "Vi bilade till Åbo."
        second = "Vi bilade till Paris."
        sources = {
            "train": read("train", [pair(first, second, label=True)]),
            "dev": read("dev", [pair(second, first, label=True)]),
            "test": read("test", [pair("Hon bilade ner.", "Han bilade till Sverige.",
                                       label=False)]),
        }
        expected = {"train": (1, 1), "dev": (1, 1), "test": (1, 0)}
        with self.assertRaisesRegex(ValueError, "train__dev=1"):
            audit_splits(sources, expected_counts=expected)
        report = audit_splits(sources, expected_counts=expected,
                              allow_known_overlap=True)
        self.assertEqual(report.swapped_pair_overlap["train__dev"], 1)
        self.assertEqual(report.exact_pair_overlap["train__dev"], 1)
        self.assertEqual(report.conflicting_shared_labels, 0)
        self.assertEqual(report.clean_test_case_ids, ("test:1",))

    def test_within_split_duplicates_preserved_for_audit(self):
        item = pair("Vi bilade till Åbo.", "Vi bilade till Paris.")
        sources = {
            "train": read("train", [item, item]),
            "dev": read("dev", [pair("Hon bilade ner.",
                                    "Han bilade till Sverige.", label=False)]),
            "test": read("test", [pair("De bilade upp golvet.",
                                      "Åsa bilade nedåt.", label=False)]),
        }
        expected = {"train": (2, 2), "dev": (1, 0), "test": (1, 0)}
        report = audit_splits(sources, expected_counts=expected)
        self.assertEqual(report.within_split_repeats["train"], 1)
        self.assertTrue(report.unrestricted_test_qualified)

    def test_empty_source_rejected_and_no_fabricated_publisher_sha(self):
        with self.assertRaisesRegex(ValueError, "empty"):
            read_jsonl(b"", split="train",
                       expected_sha256=hashlib.sha256(b"").hexdigest())
        self.assertEqual(PUBLISHER_COUNTS["train"], (4486, 2243))
        self.assertEqual(PUBLISHER_COUNTS["dev"], (500, 250))
        self.assertEqual(PUBLISHER_COUNTS["test"], (1000, 500))


if __name__ == "__main__":
    unittest.main()
