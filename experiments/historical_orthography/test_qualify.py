import unittest
import tempfile
from pathlib import Path
from qualify import load,evaluate

class Tests(unittest.TestCase):
    def test_metrics(self):
        r=evaluate([('lif','liv'),('var','var'),('var','vär')],[('lif','liv'),('bref','brev'),('var','var')])
        self.assertEqual(r['identity']['all']['correct'],1)
        self.assertEqual(r['memorizer']['all']['correct'],2)
        self.assertEqual(r['memorizer']['unseen']['correct'],0)
    def test_order(self):
        train=[('x','b'),('x','a')]; test=[('x','a')]
        self.assertEqual(evaluate(train,test),evaluate(train[::-1],test))
    def test_false_change(self):
        self.assertEqual(evaluate([('x','y')],[('x','x')])['memorizer']['unchanged']['false_change'],1)
    def test_blank_fields_and_exact_surfaces(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'data'
            for line in ('   \tliv', 'lif\t\u00a0', '  \t  '):
                with self.subTest(line=line):
                    path.write_text(line, encoding='utf-8')
                    with self.assertRaises(ValueError):
                        load(path)
            path.write_text(' a\u0308fven \t även \n', encoding='utf-8')
            self.assertEqual(load(path)[0], [(' a\u0308fven ', ' även ')])

    def test_parser(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data'; p.write_bytes('lif\tliv\n'.encode())
            self.assertEqual(load(p)[0],[('lif','liv')])
            for raw in (b'',b'a\tb\tc',b'a\t',b'\xff'):
                p.write_bytes(raw)
                with self.assertRaises(ValueError): load(p)
if __name__=='__main__': unittest.main()
