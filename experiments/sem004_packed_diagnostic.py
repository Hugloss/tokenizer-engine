"""WORD010/SEM004-D4: exact packed compound forest, experimental only."""
from functools import lru_cache


def packed(word, lexicon):
    if not isinstance(word, str) or not word or word != word.casefold() or len(word) > 128:
        raise ValueError("expected casefolded word of length 1..128")
    vocabulary = frozenset(lexicon)
    graph = {}

    @lru_cache(None)
    def visit(s):
        edges = []
        if s in vocabulary:
            edges.append(())
        for i in range(1, len(s)):
            for link in ("", "s"):
                if link and s[i:i+1] != link:
                    continue
                left, right = s[:i], s[i+len(link):]
                if right and visit(left) and visit(right):
                    edges.append((left, link, right))
        graph[s] = tuple(edges)
        return bool(edges)

    visit(word)
    return graph


def summarize(word, graph):
    """Count complete compound trees and collect heads without enumeration."""
    @lru_cache(None)
    def visit(s):
        count, heads = 0, set()
        for edge in graph[s]:
            if not edge:
                count += 1
                heads.add(s)
            else:
                left, _, right = edge
                lc, _ = visit(left)
                rc, rh = visit(right)
                count += lc * rc
                heads.update(rh)
        return count, frozenset(heads)

    count, heads, immediate = 0, set(), set()
    for edge in graph[word]:
        if edge:
            left, _, right = edge
            lc, _ = visit(left)
            rc, rh = visit(right)
            count += lc * rc
            heads.update(rh)
            immediate.add(right)
    return count, frozenset(heads), frozenset(immediate)


def main():
    from sem004_recursive_diagnostic import analyses, terminal_head, immediate_head
    lexicon = {"driv", "axel", "lager", "drivaxel", "axellager",
               "hus", "skog", "väg", "olje", "filter", "hållare", "oljefilter"}
    for word in ("drivaxellager", "axellagerhus", "skogsväg",
                 "oljefilterhållare", "xyzlager", "lager"):
        trees = analyses(word, lexicon)
        assert summarize(word, packed(word, lexicon)) == (
            len(trees), frozenset(map(terminal_head, trees)),
            frozenset(map(immediate_head, trees)))
    for n in range(2, 11):
        word = "a" * n
        assert summarize(word, packed(word, {"a"}))[0] == len(analyses(word, {"a"}))
    from math import comb
    for n in (11, 20, 32):
        word = "a" * n
        graph = packed(word, {"a"})
        count, heads, _ = summarize(word, graph)
        assert count == comb(2*n-2, n-1)//n
        assert heads == {"a"}
        print(n, count, sum(map(len, graph.values())))
    print("packed forest equivalence controls passed")


if __name__ == "__main__":
    main()
