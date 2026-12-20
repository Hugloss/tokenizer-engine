import unittest
from lexical_views import LexicalRelations

class RelationTests(unittest.TestCase):
    def setUp(self):
        self.model = LexicalRelations([["resa","färd"],["färd","transport"],["musik","sång"]])

    def test_direct(self):
        self.assertEqual(self.model.compare("RESA","färd"),(1.,1.))

    def test_no_transitive_inference(self):
        self.assertEqual(self.model.compare("resa","transport"),(0.,1.))

    def test_unknown(self):
        self.assertEqual(self.model.compare("resa","okänd"),(0.,0.))

    def test_symmetry(self):
        a,b=("resa","musik"),("färd","sång")
        self.assertEqual(self.model.signed(a,b),self.model.signed(b,a))
        self.assertNotEqual(self.model.signed(a,b),self.model.signed(a,b[::-1]))

    def test_invalid(self):
        for groups in [["resa"],[["resa","RESA"]],[["","resa"]]]:
            with self.assertRaises(ValueError):
                LexicalRelations(groups)
