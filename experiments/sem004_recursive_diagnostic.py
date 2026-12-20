"""WORD010/SEM004 diagnostic: recursive, reversible compound candidates.

Authored controls only; no trained model or generalization claim.
Run directly with Python to execute regression controls.
"""
from functools import lru_cache


class AnalysisBudgetExceeded(RuntimeError):
    """Complete enumeration exceeded the configured budget."""


def analyses(word, lexicon, *, max_word_length=128, max_nodes=10000):
    """Return all binary analyses, retaining surface linking characters."""
    if not word or word != word.casefold():
        raise ValueError("expected nonempty casefolded word")
    if any(type(n) is not int or n < 1 for n in (max_word_length, max_nodes)):
        raise ValueError("budgets must be positive integers")
    if len(word) > min(max_word_length, 128):
        raise AnalysisBudgetExceeded("word length budget exceeded")
    vocabulary = frozenset(lexicon)
    generated = 0

    def add(out, tree):
        nonlocal generated
        if generated >= max_nodes:
            raise AnalysisBudgetExceeded("tree budget exceeded")
        generated += 1
        out.append(tree)

    @lru_cache(None)
    def visit(surface):
        out = []
        if surface in vocabulary:
            add(out, (surface,))
        for i in range(1, len(surface)):
            for link in ("", "s"):
                if link and surface[i:i+1] != link:
                    continue
                right = surface[i+len(link):]
                if not right:
                    continue
                for left_tree in visit(surface[:i]):
                    for right_tree in visit(right):
                        add(out, (left_tree, link, right_tree))
        return tuple(out)

    return tuple(tree for tree in visit(word) if len(tree) == 3)


def surface(tree):
    return tree[0] if len(tree) == 1 else surface(tree[0]) + tree[1] + surface(tree[2])


def terminal_head(tree):
    return tree[0] if len(tree) == 1 else terminal_head(tree[2])


def immediate_head(tree):
    return surface(tree[2])


def main():
    lexicon = {"driv", "axel", "lager", "drivaxel", "axellager",
               "hus", "skog", "väg", "olja", "filter", "hållare",
               "olje", "oljefilter"}
    cases = {"drivaxellager": "lager", "axellagerhus": "hus",
             "skogsväg": "väg", "oljefilterhållare": "hållare"}
    for word, expected in cases.items():
        trees = analyses(word, lexicon)
        assert trees and all(surface(t) == word for t in trees)
        heads = {terminal_head(t) for t in trees}
        assert expected in heads
        # A known compound can also be an opaque lexical leaf.
        assert heads == ({"lager", "axellager"} if word == "drivaxellager" else {expected})
        print(word, sorted({immediate_head(t) for t in trees}), sorted(heads))
    assert not analyses("xyzlager", lexicon)
    assert not analyses("lager", lexicon)
    for word, kwargs in (("aaaa", {"max_nodes": 2}), ("aaaa", {"max_word_length": 3})):
        try:
            analyses(word, {"a"}, **kwargs)
        except AnalysisBudgetExceeded:
            pass
        else:
            raise AssertionError("budget was not enforced")
    print("4 positive, 2 negative and 2 budget controls passed")


if __name__ == "__main__":
    main()
