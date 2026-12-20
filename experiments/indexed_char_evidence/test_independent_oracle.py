"""Independent source-derived oracle for both experimental indexes."""
import math
import random
import re
import unittest
from collections import Counter

from tokenizer_engine.char_evidence import compile_char_evidence
from tokenizer_engine.indexed_char_evidence import compile_indexed_char_evidence
from grouped_postings import compile_grouped_postings


def grams(text, fold, sizes):
    result = set()
    for word in re.findall(r"\w+", text):
        padded = " " + (word.casefold() if fold else word) + " "
        for n in sizes:
            for i in range(len(padded) - n + 1):
                result.add(padded[i:i+n])
    return result


def oracle(docs, text, fold, sizes):
    features = [grams(doc, fold, sizes) for doc in docs]
    df = Counter(g for row in features for g in row)
    query = grams(text, fold, sizes)
    def weight(g):
        return (1 + math.log((len(docs)+1)/(df[g]+1))) ** 2
    def norm(row):
        return math.fsum(weight(g) for g in sorted(row))
    qnorm = norm(query)
    scores, matches = [], []
    for i, row in enumerate(features):
        shared = query & row
        if shared:
            matches.append(i)
        rnorm = norm(row)
        scores.append(math.fsum(weight(g) for g in sorted(shared)) /
                      math.sqrt(qnorm*rnorm) if qnorm and rnorm else 0.0)
    return tuple(scores), tuple(matches)


class IndependentOracleTests(unittest.TestCase):
    def test_source_oracle(self):
        rng = random.Random(187)
        for fold in (False, True):
            for sizes in ((1,), (3,4,5), (2,8)):
                pool = ["".join(rng.choices("abÖößM12", k=12)) for _ in range(12)]
                docs = pool * 4 + ["!!!", "M12", "m12", "a b", "ab"]
                profile = compile_char_evidence(docs, fold_case=fold, gram_sizes=sizes)
                indexed = compile_indexed_char_evidence(profile)
                grouped = compile_grouped_postings(profile)
                for text in pool + ["", "未知", "M12", "m12", "a b", "ab", "ß"]:
                    expected = oracle(docs, text, fold, sizes)
                    query = profile.prepare(text)
                    self.assertEqual(profile.cosines(query), expected[0])
                    for result in (indexed.prepare_comparison(query), grouped.compare(query)):
                        self.assertEqual((result.scores, result.matching_documents), expected)


if __name__ == "__main__":
    unittest.main()
