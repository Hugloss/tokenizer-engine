"""Authored F6 fixtures. No chunking-benefit claim."""
import unittest

from tokenizer_engine.contract import SourceText
from tokenizer_engine.hierarchy import (
    context_of, document_tree, hierarchy_annotations)

TEXT = ("Första stycket har två meningar. Här är den andra.\n\n"
        "Andra stycket, t.ex. med förkortning. Och en mening till.")


class HierarchyTests(unittest.TestCase):
    def test_blank_lines_and_tree_local_context(self):
        text = "Ett\r\n \r\nTvå"
        tree = document_tree(text)
        self.assertEqual([p.surface(text) for p in tree.children], ["Ett", "Två"])
        other = document_tree(text)
        self.assertIsNone(context_of(tree, other.children[0]))

    def test_tree_shape_and_exact_spans(self):
        tree = document_tree(TEXT)
        self.assertEqual(len(tree.children), 2)
        self.assertEqual([len(p.children) for p in tree.children], [2, 2])
        for node in tree.walk():
            self.assertEqual(node.surface(TEXT), TEXT[node.start:node.end])
        self.assertIn("t.ex.", tree.children[1].children[0].surface(TEXT))

    def test_context_recovery(self):
        tree = document_tree(TEXT)
        sentence = tree.children[1].children[0]
        paragraph = context_of(tree, sentence)
        self.assertEqual(paragraph.kind, "paragraph")
        self.assertIs(context_of(tree, paragraph), tree)
        self.assertIsNone(context_of(tree, tree))

    def test_short_record_single_paragraph(self):
        tree = document_tree("Vi tillverkar skruvar.")
        self.assertEqual(len(tree.children), 1)
        self.assertEqual(len(tree.children[0].children), 1)

    def test_empty(self):
        self.assertEqual(document_tree("").children, ())
        self.assertEqual(document_tree("  \n\n ").children, ())

    def test_annotations_layer(self):
        source = SourceText(TEXT)
        annotations = hierarchy_annotations(source)
        kinds = [a.kind for a in annotations]
        self.assertEqual(kinds.count("sentence"), 4)
        self.assertEqual(kinds.count("segment"), 2)


if __name__ == "__main__":
    unittest.main()
