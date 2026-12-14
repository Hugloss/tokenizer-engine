"""Loopback-only public LLM benchmark; synthetic fake HTTP server, no model."""

from contextlib import contextmanager, redirect_stdout, redirect_stderr
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from benchmarks.context_challenges import run_local_chat_choice as bench
from benchmarks.context_challenges.meaning_choice import PUBLIC_CASES, load_cases


@contextmanager
def fake_server(*, malformed_on=None, redirect=False):
    seen=[]
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass
        def do_POST(self):
            length=int(self.headers['Content-Length'])
            body=json.loads(self.rfile.read(length))
            seen.append({'path':self.path,'body':body})
            if redirect:
                self.send_response(302)
                self.send_header('Location','https://example.invalid/please-do-not-follow')
                self.end_headers()
                return
            if malformed_on==len(seen):
                result={'choices':[{'finish_reason':'length','message':{'content':'{"choice_id":"a"}'}}]}
            else:
                result={'choices':[{'finish_reason':'stop','message':{'content':'{"choice_id":"a"}'}}]}
            payload=json.dumps(result).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        yield f'http://127.0.0.1:{server.server_port}',seen
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


class LocalChoiceRunnerTests(unittest.TestCase):
    def test_loopback_urls_only(self):
        for origin in ('http://127.0.0.1:8000','http://localhost:8000/v1',
                       'http://[::1]:8000/','https://127.0.0.1:443'):
            self.assertTrue(bench.local_chat_endpoint(origin).endswith('/v1/chat/completions'))
        for origin in ('https://model.example.com','http://10.2.3.4:8000',
                       'http://localhost:8000/v1/chat/completions',
                       'http://127.0.0.1:8000/foo',
                       'http://localhost:8000@evil.example',
                       'http://localhost:8000?api_key=SECRET',
                       'file:///tmp/secret.jsonl','http://localhost:0'):
            with self.subTest(origin=origin),self.assertRaises(ValueError):
                bench.local_chat_endpoint(origin)
        for endpoint in ('https://model.example.com/v1/chat/completions',
                         'http://127.0.0.1:8000/random'):
            with self.assertRaises(ValueError):
                bench.require_loopback_chat_endpoint(endpoint)

    def test_exact_choice_json_and_stop_are_required(self):
        def wrap(content,finish='stop'):
            return json.dumps({'choices':[{'finish_reason':finish,
                                          'message':{'content':content}}]}).encode()
        self.assertEqual(bench.parse_choice_reply(wrap('{"choice_id":"a"}'),{'a','b'}),'a')
        self.assertIsNone(bench.parse_choice_reply(wrap('{"choice_id":null}'),{'a','b'}))
        for payload in (wrap('```json\n{"choice_id":"a"}\n```'),
                        wrap('{"choice_id":"z"}'),
                        wrap('{"choice_id":"a","explanation":"unsafe"}'),
                        wrap('{"choice_id":"a"}','length'),
                        b'not JSON', b'\xff'):
            with self.subTest(payload=payload[:15]),self.assertRaises(bench.ModelReplyError):
                bench.parse_choice_reply(payload,{'a','b'})

    def test_full_public_fixture_with_fake_model_has_no_gold_in_network_requests(self):
        with fake_server() as (origin,seen),tempfile.TemporaryDirectory() as work:
            output=Path(work)/'predictions.jsonl'
            out,err=io.StringIO(),io.StringIO()
            with redirect_stdout(out),redirect_stderr(err):
                result=bench.run(['--model','synthetic', '--base-url',origin,
                                  '--output',str(output), '--disable-thinking'])
            self.assertEqual(result,0,err.getvalue())
            self.assertEqual(err.getvalue(),'')
            summary=json.loads(out.getvalue())
            self.assertEqual(summary['status'],'complete')
            self.assertEqual(summary['cases'],65)
            self.assertEqual(summary['metrics']['wrong_choice_on_answerable_n'],31)
            self.assertEqual(len(seen),65)
            self.assertTrue(output.exists())
            for call in seen:
                self.assertEqual(call['path'],'/v1/chat/completions')
                body=call['body']
                self.assertEqual(body['temperature'],0)
                self.assertEqual(body['chat_template_kwargs'],{'enable_thinking':False})
                user=json.loads(body['messages'][1]['content'])
                self.assertEqual(set(user),{'id','text','focus','occurrence','options'})
                self.assertNotIn('gold_choice',body['messages'][1]['content'])
                self.assertNotIn('rationale',body['messages'][1]['content'])
            preds=[json.loads(line) for line in output.read_text().splitlines()]
            self.assertEqual(len(preds),65)
            self.assertTrue(all(set(row)=={'id','choice_id'} for row in preds))
            self.assertTrue(all(row['choice_id']=='a' for row in preds))

    def test_malformed_second_response_keeps_no_partial_receipt(self):
        with fake_server(malformed_on=2) as (origin, seen),tempfile.TemporaryDirectory() as work:
            output=Path(work)/'partial.jsonl'
            out,err=io.StringIO(),io.StringIO()
            with redirect_stdout(out),redirect_stderr(err):
                status=bench.run(['--model','synthetic','--base-url',origin,'--output',str(output)])
            self.assertEqual(status,2)
            self.assertEqual(len(seen),2)
            self.assertFalse(output.exists())
            self.assertEqual(out.getvalue(),'')
            self.assertEqual(err.getvalue(),'public local model benchmark failed: ModelReplyError\n')

    def test_http_redirect_is_not_followed_and_does_not_write_output(self):
        with fake_server(redirect=True) as (origin, seen),tempfile.TemporaryDirectory() as work:
            output=Path(work)/'should-not-exist.jsonl'
            out,err=io.StringIO(),io.StringIO()
            with redirect_stdout(out),redirect_stderr(err):
                status=bench.run(['--model','synthetic','--base-url',origin,'--output',str(output)])
            self.assertEqual(status,2)
            self.assertEqual(len(seen),1)
            self.assertFalse(output.exists())
            self.assertIn('failed:',err.getvalue())
            self.assertNotIn('example.invalid',err.getvalue())

    def test_direct_single_request_cannot_send_private_text_or_forged_options(self):
        from urllib import request
        from benchmarks.context_challenges.meaning_choice import model_inputs
        with PUBLIC_CASES.open(encoding='utf-8') as source:
            first = next(model_inputs(load_cases(source)))
        opener = request.build_opener(request.ProxyHandler({}), bench.NoRedirect())
        with fake_server() as (origin, seen):
            endpoint = bench.local_chat_endpoint(origin)
            for fake in (dict(first, text='HEMLIG FRÅGA ' + first['text']),
                         dict(first, options=[{'id':'a','meaning':'PRIVATE'}])):
                with self.assertRaisesRegex(ValueError, 'authored public'):
                    bench.choose_for_public_case(opener, endpoint, 'synthetic', fake,
                                                 timeout=2, max_tokens=8, disable_thinking=False,
                                                 api_key=None)
            self.assertEqual(seen, [])

    def test_programmatic_nonpublic_cohort_rejected_before_network(self):
        with PUBLIC_CASES.open(encoding='utf-8') as source:
            public = load_cases(source)
        changed = list(public)
        changed[0] = dict(changed[0], text='HEMLIG FRÅGA: ' + changed[0]['text'])
        with fake_server() as (origin, seen):
            with self.assertRaisesRegex(ValueError, 'authored public'):
                bench.predict_all_public(tuple(changed), model='synthetic',
                                         endpoint=bench.local_chat_endpoint(origin))
            self.assertEqual(seen, [])

    def test_no_overwriting_existing_receipts(self):
        with tempfile.TemporaryDirectory() as work:
            path=Path(work)/'receipt.jsonl'
            path.write_text('prior failure preserved\n')
            with self.assertRaises(ValueError):
                bench.save_predictions(path,{'x':None})
            self.assertEqual(path.read_text(),'prior failure preserved\n')

    def test_no_private_dataset_options_or_remote_host_access_in_cli(self):
        with tempfile.TemporaryDirectory() as work:
            path=Path(work)/'not-created.jsonl'
            out,err=io.StringIO(),io.StringIO()
            with redirect_stdout(out),redirect_stderr(err):
                self.assertEqual(bench.run(['--model','synthetic','--base-url','https://remote.example',
                                            '--output',str(path)]),2)
            self.assertEqual(out.getvalue(),'')
            self.assertFalse(path.exists())


if __name__=='__main__':
    unittest.main()
