from io import BytesIO
import unittest
from xml.sax.saxutils import quoteattr
from tokenizer_engine.saldo_morphology import project_saldo_c7


def entry(identity, lemma, pos, forms):
    def feat(a,v):
        return f'<feat att={quoteattr(a)} val={quoteattr(v)}/>'
    return '<LexicalEntry><Lemma><FormRepresentation>' + ''.join(
        feat(a,v) for a,v in [('lemgram',identity),('writtenForm',lemma),('partOfSpeech',pos)]
    )+'</FormRepresentation></Lemma>'+''.join(
        '<WordForm>'+feat('writtenForm',w)+feat('msd',tag)+'</WordForm>'
        for w,tag in forms)+'</LexicalEntry>'


def project(entries, targets):
    return project_saldo_c7(BytesIO(('<Lexicon>'+''.join(entries)+'</Lexicon>').encode()),
         frozenset(targets), expected_entries=len(entries), source_attested=True)


class SaldoProjectionTests(unittest.TestCase):
    def test_exact_paradigm_and_compound_only_not_admitted(self):
        x=project([entry('a','mutter','nn',[('muttrar','pl indef nom'),
             ('muttrar','pl indef gen'),('mutter','ci'),('mutters','sms'),
             ('muttrarna','pl def nom')])],
             ['mutter','muttrar','muttrarna','mutters','muttern'])
        self.assertEqual(x.accepted_surfaces,{'mutter','muttrar','muttrarna'})
        self.assertEqual(x.excluded_surfaces,{'mutters'})
        self.assertEqual(x.analyzer.analyze_inflection('muttrar').relations[0].target.lemma,'mutter')
        self.assertEqual(x.diagnostics['query_dispositions']['unattested'],1)

    def test_competing_unsupported_and_global_duplicate_bases(self):
        x=project([entry('a','lag','nn',[('lagar','pl indef nom')]),
             entry('b','laga','vb',[('lagar','pres ind aktiv')]),
             entry('c','LAG','pm',[]),entry('d','skruv','nn',[('skruvar','pl indef nom')]),
             entry('e','skruvar','pm',[]),entry('f','såg','nn',[])],
             ['lag','lagar','laga','skruv','skruvar','såg'])
        self.assertEqual(x.accepted_surfaces,{'laga','skruv','såg'})
        self.assertEqual(x.excluded_surfaces,{'lag','lagar','skruvar'})

    def test_unknown_tag_and_component_must_not_add_identity(self):
        x=project([entry('a','såg','nn',[('sågar','unreviewed'),
                              ('sågade','pret_part indef sg u nom'),
                              ('sågdel','ci')]),
                   entry('b','vara','vb',[('såg','inf aktiv 1:1-2')])],
                    ['såg','sågar','sågade','sågdel','vara'])
        self.assertEqual(x.accepted_surfaces,{'såg','vara'})
        self.assertEqual(x.excluded_surfaces,{'sågar','sågade','sågdel'})

    def test_repeated_optional_inherent_is_not_identity_ambiguity(self):
        e=entry('a','såg','nn',[])
        e=e.replace('</FormRepresentation>',
            '<feat att="inherent" val="a"/><feat att="inherent" val="b"/></FormRepresentation>')
        x=project([e],['såg'])
        self.assertEqual(x.accepted_surfaces,{'såg'})
        bad=e.replace('</FormRepresentation>','<feat att="partOfSpeech" val="vb"/></FormRepresentation>')
        with self.assertRaisesRegex(ValueError,'unique'):
            project([bad],['såg'])

    def test_base_ambiguity_is_independent_of_other_queries(self):
        rows=[entry('a','sken','nn',[('skenet','sg def nom')]),
              entry('b','skina','vb',[('sken','pret ind aktiv')]),
              entry('c','såg','nn',[])]
        for queries in (['skenet','såg'], ['skenet','sken','såg']):
            x=project(rows, queries)
            self.assertEqual(x.accepted_surfaces,{'såg'})
            self.assertIn('skenet',x.excluded_surfaces)

    def test_requires_exact_count_no_duplicate_lexical_id(self):
        e=entry('a','såg','nn',[])
        with self.assertRaisesRegex(ValueError,'identity repeated'):
            project([e,e],['såg'])
        with self.assertRaisesRegex(ValueError,'attestation'):
            project_saldo_c7(None,frozenset({'såg'}))
        with self.assertRaisesRegex(ValueError,'entry count'):
            project_saldo_c7(BytesIO(('<Lexicon>'+e+'</Lexicon>').encode()),
                frozenset({'såg'}),expected_entries=2,source_attested=True)
