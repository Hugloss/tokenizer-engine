"""Authored, task-specific semantic-choice challenge; no private bank fixtures."""

from contextlib import redirect_stdout, redirect_stderr
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from benchmarks.context_challenges import meaning_choice as bench


class MeaningChoiceBenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with bench.PUBLIC_CASES.open(encoding='utf-8') as inp:
            cls.cases = bench.load_cases(inp)

    def test_quality_dimensions_and_held_abstention_controls(self):
        self.assertGreaterEqual(len(self.cases), 60)
        phenomena = {c['phenomenon'] for c in self.cases}
        self.assertTrue({'polysemy','synonym','metaphor','idiom','compound','negation',
                         'coreference','attachment','pragmatics'} <= phenomena)
        self.assertGreaterEqual(sum(c['gold_choice'] is None for c in self.cases), 6)
        self.assertTrue(all(c['id'].startswith('mc-') for c in self.cases))
        same = [c for c in self.cases if 'Jag bilade ner till Italien' in c['text']]
        self.assertEqual(len(same), 2)
        self.assertEqual(same[0]['text'], same[1]['text'])
        self.assertNotEqual(same[0]['occurrence'], same[1]['occurrence'])
        self.assertNotEqual(bench._gold_interpretation(same[0]), bench._gold_interpretation(same[1]))

    def test_perfect_oracle_is_only_scoring_contract_not_model(self):
        predictions = {c['id']:c['gold_choice'] for c in self.cases}
        scored = bench.score(self.cases, predictions)
        self.assertEqual(scored['exact_accuracy'], 1.0)
        self.assertEqual(scored['selected_accuracy'], 1.0)
        self.assertEqual(scored['answerable_coverage'], 1.0)
        self.assertEqual(scored['abstention_accuracy'], 1.0)
        self.assertEqual(scored['contrast_groups'], scored['contrast_groups_exact'])
        self.assertGreaterEqual(scored['contrast_groups'], 15)

    def test_abstain_everywhere_not_high_accuracy(self):
        predictions = {c['id']:None for c in self.cases}
        scored = bench.score(self.cases,predictions)
        self.assertEqual(scored['answerable_coverage'], 0)
        self.assertEqual(scored['answerable_accuracy'], 0)
        self.assertIsNone(scored['selected_accuracy'])
        self.assertEqual(scored['abstention_accuracy'], 1)
        self.assertLess(scored['exact_accuracy'], 0.2)

    def test_naive_first_choice_is_imperfect_and_reports_unsafe_substitutions(self):
        predictions = {c['id']:'a' for c in self.cases}
        scored = bench.score(self.cases,predictions)
        self.assertGreater(scored['unsafe_choice_on_ambiguous_n'],0)
        self.assertGreater(scored['wrong_choice_on_answerable_n'],0)
        self.assertEqual(scored['answerable_coverage'],1.0)
        self.assertLess(scored['contrast_groups_exact'],scored['contrast_groups'])

    def test_model_facing_inputs_never_include_gold_or_editorial_hints(self):
        for row in bench.model_inputs(self.cases):
            self.assertEqual(set(row), {'id','text','focus','occurrence','options'})
            self.assertTrue(all(set(opt)=={'id','meaning'} for opt in row['options']))
        output,error=io.StringIO(),io.StringIO()
        with redirect_stdout(output),redirect_stderr(error):
            status=bench.run(['inputs'])
        self.assertEqual(status,0)
        self.assertEqual(error.getvalue(),'')
        records=[json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual(len(records),len(self.cases))
        self.assertTrue(all('gold_choice' not in row and 'rationale' not in row and
                            'group' not in row and 'phenomenon' not in row for row in records))

    def test_prediction_validation_disallows_missing_duplicates_and_invalid_options(self):
        row=self.cases[0]
        valid=json.dumps({'id':row['id'],'choice_id':'a'})+'\n'
        for serialized in (valid, valid*2, '{"id":"unknown","choice_id":"a"}\n',
                           json.dumps({'id':row['id'],'choice_id':'Z'})+'\n'):
            with self.assertRaises(ValueError):
                bench.load_predictions(io.StringIO(serialized),self.cases)

    def test_schema_refuses_duplicate_targets_and_forged_gold(self):
        row=dict(self.cases[0]); row['gold_choice']='z'
        with self.assertRaises(ValueError):
            bench.load_cases(io.StringIO(json.dumps(row,ensure_ascii=False)))
        row=dict(self.cases[0]); row['occurrence']=100
        with self.assertRaises(ValueError):
            bench.load_cases(io.StringIO(json.dumps(row,ensure_ascii=False)))
        duplicated=json.dumps(self.cases[0],ensure_ascii=False)
        with self.assertRaises(ValueError):
            bench.load_cases(io.StringIO(duplicated+'\n'+duplicated+'\n'))

    def test_private_export_is_rejected_without_emitting_secret(self):
        output,error=io.StringIO(),io.StringIO()
        with redirect_stdout(output),redirect_stderr(error):
            with self.assertRaises(SystemExit) as caught:
                bench.run(['inputs','--private','--cases','/private/never.txt'])
        self.assertEqual(caught.exception.code,2)
        self.assertEqual(output.getvalue(),'')
        self.assertNotIn('/private/',error.getvalue())

    def test_private_score_default_hides_metrics_and_source_text(self):
        records=[dict(c) for c in self.cases]
        records[0]['text']='HEMLIG FRÅGA 🐎: '+records[0]['text']
        with tempfile.TemporaryDirectory() as work:
            source=Path(work)/'private_source.jsonl'
            prediction=Path(work)/'private_prediction.jsonl'
            source.write_text(''.join(json.dumps(c,ensure_ascii=False)+'\n' for c in records),encoding='utf8')
            prediction.write_text(''.join(json.dumps({'id':c['id'],'choice_id':c['gold_choice']})+'\n'
                                          for c in records),encoding='utf8')
            stdout,stderr=io.StringIO(),io.StringIO()
            with redirect_stdout(stdout),redirect_stderr(stderr):
                result=bench.run(['score','--private','--cases',str(source),
                                  '--predictions',str(prediction)])
            self.assertEqual(result,0,stderr.getvalue())
            self.assertEqual(json.loads(stdout.getvalue()),{'status':'scored','checked':len(records)})
            self.assertEqual(stderr.getvalue(),'')
            self.assertNotIn('HEMLIG',stdout.getvalue())
            self.assertNotIn(records[0]['id'],stdout.getvalue())
            stdout,stderr=io.StringIO(),io.StringIO()
            with redirect_stdout(stdout),redirect_stderr(stderr):
                result=bench.run(['score','--private','--cases',str(source),
                                  '--predictions',str(prediction),'--local-metrics'])
            self.assertEqual(result,0)
            self.assertEqual(json.loads(stdout.getvalue()),
                             {'status':'scored','checked':len(records),
                              'accuracy_rounded':1.0,'coverage_rounded':1.0})

    def test_tiny_private_cohort_and_syntax_error_fail_generic(self):
        with tempfile.TemporaryDirectory() as work:
            source=Path(work)/'sensitive.jsonl'; pred=Path(work)/'pred.jsonl'
            row=dict(self.cases[0]);row['text']='PRIVAT HEMLIG 🐎 '+row['text']
            source.write_text(json.dumps(row,ensure_ascii=False)+'\n',encoding='utf8')
            pred.write_text(json.dumps({'id':row['id'],'choice_id':row['gold_choice']})+'\n',encoding='utf8')
            for broken in (False,True):
                if broken: source.write_text('{BAD JSON FROM PRIVATE DATA\n',encoding='utf8')
                stdout,stderr=io.StringIO(),io.StringIO()
                with redirect_stdout(stdout),redirect_stderr(stderr):
                    status=bench.run(['score','--private','--cases',str(source),
                                      '--predictions',str(pred)])
                self.assertEqual(status,2)
                self.assertEqual(stdout.getvalue(),'')
                self.assertEqual(stderr.getvalue(),'private meaning benchmark rejected input\n')


if __name__=='__main__':
    unittest.main()
