"""Public context-dependent interpretation-choice challenge; private fail-closed mode.

This evaluates selection between *authored interpretations*, not generative
paraphrase quality, trained tokenizer accuracy, or a certified Swedish gold set.
Private case text and identifiers must never appear in tool output.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

from tokenizer_engine.sense_fusion import find_mentions

from .benchmark import _rows, _text_integrity

PUBLIC_CASES = Path(__file__).with_name('meaning_choice_cases.jsonl')
CASE_FIELDS = frozenset({'id','group','phenomenon','language','text','focus',
                         'occurrence','options','gold_choice','rationale'})
PRED_FIELDS = frozenset({'id','choice_id'})
PRIVATE_MIN_N = 30


def _short(value: object, max_len: int = 600) -> bool:
    return type(value) is str and bool(value.strip()) and len(value) <= max_len


def _check_case(row: dict) -> None:
    if (not all(_short(row[x], 128) for x in ('id', 'group', 'phenomenon', 'focus'))
            or not _short(row['rationale']) or row['language'] not in ('sv', 'en')
            or type(row['occurrence']) is not int or row['occurrence'] < 0):
        raise ValueError('invalid case metadata')
    _text_integrity(row['text'])
    mentions = find_mentions(row['text'], row['focus'])
    if row['occurrence'] >= len(mentions):
        raise ValueError('focus must be a whole-word occurrence')
    selection = mentions[row['occurrence']]
    if row['text'][selection.start:selection.end].casefold() != row['focus'].casefold():
        raise ValueError('focus span mismatch')
    options = row['options']
    if type(options) is not list or not 2 <= len(options) <= 4:
        raise ValueError('need two to four interpretations')
    expected = [chr(ord('a')+i) for i in range(len(options))]
    if [opt.get('id') if type(opt) is dict else None for opt in options] != expected:
        raise ValueError('choice IDs must be consecutively ordered')
    seen_meanings = set()
    for opt in options:
        if set(opt) != {'id','meaning'} or not _short(opt['meaning']):
            raise ValueError('invalid interpretation option')
        _text_integrity(opt['meaning'])
        normalized = ' '.join(opt['meaning'].casefold().split())
        if normalized in seen_meanings:
            raise ValueError('duplicate interpretation')
        seen_meanings.add(normalized)
    if row['gold_choice'] is not None and row['gold_choice'] not in expected:
        raise ValueError('gold choice is not among the choices')


def load_cases(stream) -> tuple[dict, ...]:
    records = tuple(_rows(stream, required_fields=CASE_FIELDS))
    ids, targets = set(), set()
    for record in records:
        _check_case(record)
        target = (record['text'], record['focus'].casefold(), record['occurrence'])
        if record['id'] in ids or target in targets:
            raise ValueError('duplicate case or target')
        ids.add(record['id'])
        targets.add(target)
    return records


def model_inputs(cases: tuple[dict, ...]):
    """Gold, rationale, phenomenon and groups are *never* model input fields."""
    for row in cases:
        yield {key:row[key] for key in ('id','text','focus','occurrence','options')}


def load_predictions(stream, cases: tuple[dict, ...]) -> dict[str, str | None]:
    choices = {row['id']: {opt['id'] for opt in row['options']} for row in cases}
    result = {}
    for pred in _rows(stream, required_fields=PRED_FIELDS):
        ident = pred['id']
        if type(ident) is not str or ident not in choices or ident in result:
            raise ValueError('unknown or duplicate prediction')
        choice = pred['choice_id']
        if choice is not None and (type(choice) is not str or choice not in choices[ident]):
            raise ValueError('invalid prediction choice')
        result[ident] = choice
    if result.keys() != choices.keys():
        raise ValueError('predictions must cover the entire cohort')
    return result


def _gold_interpretation(row):
    return next((opt['meaning'] for opt in row['options']
                 if opt['id'] == row['gold_choice']), None)


def score(cases: tuple[dict, ...], predictions: dict[str, str | None],
          *, private: bool = False, local_metrics: bool = False) -> dict:
    if len(predictions) != len(cases) or predictions.keys() != {x['id'] for x in cases}:
        raise ValueError('predictions must cover the entire cohort')
    for row in cases:
        if predictions[row['id']] is not None and predictions[row['id']] not in {x['id'] for x in row['options']}:
            raise ValueError('unknown choice for case')
    n = len(cases)
    if not n:
        raise ValueError('empty cohort')
    if private and n < PRIVATE_MIN_N:
        raise ValueError('small private cohorts cannot be scored')
    if private and not local_metrics:
        # Default private mode is valid/scored but reveals no answer distribution.
        return {'status': 'scored', 'checked': n}
    clear = [row for row in cases if row['gold_choice'] is not None]
    abstain = [row for row in cases if row['gold_choice'] is None]
    selected = [row for row in clear if predictions[row['id']] is not None]
    correct = sum(predictions[row['id']] == row['gold_choice'] for row in cases)
    group_rows = defaultdict(list)
    for row in cases:
        group_rows[row['group']].append(row)
    contrast = [rows for rows in group_rows.values()
                if len({_gold_interpretation(row) for row in rows}) > 1]
    report = {
        'status': 'scored', 'n': n,
        'exact_accuracy': correct / n,
        'answerable_n': len(clear),
        'answerable_accuracy': (sum(predictions[row['id']] == row['gold_choice'] for row in clear)
                                / len(clear) if clear else None),
        'answerable_coverage': (len(selected)/len(clear) if clear else None),
        'selected_accuracy': (sum(predictions[row['id']] == row['gold_choice'] for row in selected)
                              / len(selected) if selected else None),
        'abstention_controls_n': len(abstain),
        'abstention_accuracy': (sum(predictions[row['id']] is None for row in abstain) / len(abstain)
                                if abstain else None),
        'unsafe_choice_on_ambiguous_n': sum(predictions[row['id']] is not None for row in abstain),
        'wrong_choice_on_answerable_n': sum(predictions[row['id']] not in (None,row['gold_choice'])
                                            for row in clear),
        'false_abstention_on_answerable_n': sum(predictions[row['id']] is None for row in clear),
    }
    if private:
        # Opt-in *local-only* aggregate values; suppress small per-group counts.
        return {'status': 'scored', 'checked': n,
                'accuracy_rounded': round(report['exact_accuracy'], 2),
                'coverage_rounded': (round(report['answerable_coverage'], 2)
                                     if report['answerable_coverage'] is not None else None)}
    report['contrast_groups'] = len(contrast)
    report['contrast_groups_exact'] = sum(all(predictions[row['id']] == row['gold_choice']
                                               for row in rows) for rows in contrast)
    by_type = defaultdict(list)
    for row in cases:
        by_type[row['phenomenon']].append(row)
    report['phenomena'] = {name: {'n':len(rows),
                                   'accuracy': sum(predictions[row['id']] == row['gold_choice']
                                                   for row in rows)/len(rows)}
                           for name,rows in sorted(by_type.items())}
    # Never include predicted choices or case-specific errors in any mode.
    return report


def run(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Public interpretation challenge; no model is bundled')
    parser.add_argument('mode', choices=('validate','inputs','score'))
    parser.add_argument('--cases', help='private local JSONL file; not supported for model-input export')
    parser.add_argument('--predictions', help='prediction JSONL file for scoring')
    parser.add_argument('--private', action='store_true', help='suppress case details and errors')
    parser.add_argument('--local-metrics', action='store_true', help='opt in to coarse private metrics on your local terminal')
    args = parser.parse_args(argv)
    # Validate command combinations without echoing paths. No private input export.
    if args.cases and not args.private:
        parser.error('custom cases require --private')
    if args.private and not args.cases:
        parser.error('--private requires --cases')
    if args.mode == 'inputs' and (args.private or args.predictions or args.local_metrics):
        parser.error('model-input export is public-only')
    if (args.mode == 'score') != bool(args.predictions):
        parser.error('score requires --predictions, other modes reject it')
    if args.local_metrics and (not args.private or args.mode != 'score'):
        parser.error('--local-metrics requires private score')
    try:
        with (Path(args.cases) if args.cases else PUBLIC_CASES).open(encoding='utf-8') as stream:
            cases = load_cases(stream)
        if args.mode == 'validate':
            report = {'status':'valid','cases':len(cases)}
        elif args.mode == 'inputs':
            for record in model_inputs(cases):
                print(json.dumps(record, ensure_ascii=False, separators=(',',':'), allow_nan=False))
            return 0
        else:
            with Path(args.predictions).open(encoding='utf-8') as stream:
                predictions = load_predictions(stream, cases)
            report = score(cases, predictions, private=args.private, local_metrics=args.local_metrics)
        print(json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(',',':'), allow_nan=False))
        return 0
    except Exception as exc:
        print('private meaning benchmark rejected input' if args.private
              else f'meaning benchmark rejected input: {type(exc).__name__}: {exc}',
              file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(run())
