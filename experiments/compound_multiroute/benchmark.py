"""EXP014: same-model, bounded multi-route vs single-route token count diagnostic.

Uses the unchanged authored EXP008 fixture, *not* Swedish gold. Four raw-only
SentencePiece models; no model checkpoint is committed or claimed to generalize.
"""

import argparse
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
import tempfile

import sentencepiece as spm
from sentencepiece import sentencepiece_model_pb2 as pb2
from tokenizer_engine.compounds import CompoundTokenizer
from tokenizer_engine.compound_routing import route_decision

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / 'compound_lattice'))
from fixture import make_fixture   # noqa: E402
sys.path.pop(0)


def options(family, cap, input_path, model_prefix):
    return {'input':str(input_path), 'model_prefix':str(model_prefix),
            'model_type':family, 'vocab_size':cap, 'character_coverage':1.0,
            'byte_fallback':True, 'hard_vocab_limit':False, 'num_threads':2,
            'input_sentence_size':0, 'shuffle_input_sentence':False,
            'normalization_rule_name':'identity', 'add_dummy_prefix':False,
            'remove_extra_whitespaces':False, 'split_by_whitespace':False,
            'bos_id':-1, 'eos_id':-1, 'pad_id':-1, 'unk_id':0}


def model_identity(raw: bytes) -> dict[str, str]:
    """Keep the raw file hash AND a path-insensitive comparison fingerprint.

    This is not a replacement model. Only trainer_spec.input and model_prefix
    metadata are erased before deterministic protobuf reserialization.
    """
    model = pb2.ModelProto()
    model.ParseFromString(raw)
    model.trainer_spec.ClearField('input')
    model.trainer_spec.ClearField('model_prefix')
    return {'model_sha256':hashlib.sha256(raw).hexdigest(),
            'path_neutral_sha256':hashlib.sha256(
                model.SerializeToString(deterministic=True)).hexdigest()}


def paired(rows, left, right):
    differences = [row[right]-row[left] for row in rows]
    return {'baseline':sum(row[left] for row in rows),
            'candidate':sum(row[right] for row in rows),
            'delta':sum(differences),
            'gains':sum(x<0 for x in differences),
            'losses':sum(x>0 for x in differences),
            'ties':sum(x==0 for x in differences)}


def run():
    vocab, splits = make_fixture()
    t = CompoundTokenizer(vocab)
    originals = [row.word for row in splits['train']]*8 + sorted(vocab)
    corpus = '\n'.join(originals)+'\n'
    assert len(originals) == 1013
    assert sum(len(s.encode('utf-8')) for s in originals)==11366
    output={'synthetic':True,'family_caps':[],'sizes':{s:len(rows) for s,rows in splits.items()},
            'training_original_bytes':11366,'rows':[]}
    with tempfile.TemporaryDirectory(prefix='exp014-') as tmp:
        folder=Path(tmp)
        path=folder/'train.txt'
        path.write_text(corpus,encoding='utf-8')
        for family in ('bpe','unigram'):
            for cap in (384,512):
                prefix=folder/f'{family}_{cap}'
                spm.SentencePieceTrainer.train(**options(family,cap,path,prefix))
                model_path=prefix.with_suffix('.model')
                model=spm.SentencePieceProcessor(model_file=str(model_path))
                encode=lambda s:model.encode(s,out_type=int)
                decode=lambda ids:model.decode(ids)
                counters={'encode_calls_top8':0,'decode_calls_top8':0,
                          'candidate_ids_rejected':0,'lexical_collisions':0,
                          'protected_known_words':0,'selected_top8':0}
                split_rows={}
                for split in ('validation','test'):
                    r=[]
                    for row in splits[split]:
                        decision=t.decide(row.word,top_k=8)
                        d1=replace(decision, alternatives=decision.alternatives[:1])
                        first=route_decision(d1,encode,decode,protect_known_words=True)
                        more=route_decision(decision,encode,decode,protect_known_words=True)
                        optout=route_decision(decision,encode,decode,protect_known_words=False)
                        whole=model.encode(row.word,out_type=int)
                        ids={'whole':tuple(whole),'top1':first.ids,
                             'top8':more.ids,'top8_unprotected':optout.ids}
                        if any(model.decode(list(v)).encode('utf-8')!=row.word.encode('utf-8')
                               for v in ids.values()):
                            raise ValueError(f'round-trip failed for {row.source_id}')
                        item={'source_id':row.source_id,'word':row.word,'group':row.group,
                              'family':family,'cap':cap,'split':split,
                              **{k:len(v) for k,v in ids.items()},
                              'chosen_top8':more.source,
                              'lexical_collision':decision.abstained,
                              'protected_known_word':more.protected_known_word,
                              'candidate_outcomes':[c.outcome for c in more.candidates]}
                        r.append(item)
                        counters['encode_calls_top8']+=more.encoder_calls
                        counters['decode_calls_top8']+=more.decoder_calls
                        counters['candidate_ids_rejected']+=sum(c.exact is False for c in more.candidates)
                        counters['lexical_collisions']+=decision.abstained
                        counters['protected_known_words']+=more.protected_known_word
                        counters['selected_top8']+=more.source=='compound'
                    split_rows[split]=r
                    output['rows'].extend(r)
                output['family_caps'].append({'family':family,'cap':cap,
                    'realized_vocab':model.vocab_size(),
                    **model_identity(model_path.read_bytes()),
                    'training_sha256':hashlib.sha256(corpus.encode()).hexdigest(),
                    'validation':{'top1_vs_whole':paired(split_rows['validation'],'whole','top1'),
                                  'top8_vs_whole':paired(split_rows['validation'],'whole','top8'),
                                  'top8_vs_top1':paired(split_rows['validation'],'top1','top8')},
                    'test':{'top1_vs_whole':paired(split_rows['test'],'whole','top1'),
                            'top8_vs_whole':paired(split_rows['test'],'whole','top8'),
                            'top8_vs_top1':paired(split_rows['test'],'top1','top8'),
                            'unprotected_vs_whole':paired(split_rows['test'],'whole','top8_unprotected')},
                    'counts':counters})
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():parser.error('never overwrite finished receipts')
    cpus=sorted(os.sched_getaffinity(0))
    if len(cpus)!=2:raise RuntimeError('exactly two CPU-affinity cores required')
    sources=(ROOT/'src/tokenizer_engine/compounds.py',
             ROOT/'src/tokenizer_engine/compound_routing.py',
             HERE.parent/'compound_lattice/fixture.py',Path(__file__))
    before={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    body=run()
    after={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    if before!=after:raise RuntimeError('source changed during fit')
    receipt={'experiment':'014','source_sha256':before,'cpu_affinity':cpus,
             'python':platform.python_version(),'sentencepiece':spm.__version__,**body}
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open('x',encoding='utf-8') as f:
        json.dump(receipt,f,sort_keys=True,ensure_ascii=False,allow_nan=False)
        f.write('\n')
    for r in receipt['family_caps']:
        print(r['family'],r['cap'],r['realized_vocab'],r['test'])

if __name__=='__main__':main()
