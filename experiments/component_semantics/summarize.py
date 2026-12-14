"""Independent EXP005 receipt auditor; never imports model/training code."""

from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import statistics

ROOT = Path(__file__).parent
SOURCE_COMMIT = '4a3d0e2a52b99569554e0f87deb7e36f60f24fbb'
TRACKS = ('cued', 'opaque')
ARMS = ('char_tfidf_lr', 'global', 'ends', 'all', 'all_positive', 'all_shuffled')
SEEDS = (11, 23, 37)
COHORTS = ('validation_recombination', 'validation_unseen', 'test_recombination',
           'test_modifier', 'test_head', 'test_both')
SIZES = {'train':540,'validation_recombination':180,'validation_unseen':396,
         'test_recombination':180,'test_modifier':180,'test_head':180,'test_both':36}


def audit(receipts):
    expected={(t,a,s) for t in TRACKS for a in ARMS for s in ((0,) if a=='char_tfidf_lr' else SEEDS)}
    seen={}; sources={}; fixtures={}; source_hashes=None
    for path in sorted(receipts.glob('*.json')):
        raw=path.read_bytes()
        d=json.loads(raw,parse_constant=lambda k: (_ for _ in ()).throw(ValueError('nonfinite JSON')))
        run=d['run']; key=(d['track'],run['arm'],run['seed'])
        if key not in expected or key in seen:
            raise ValueError(f'unexpected or duplicate fit {key}')
        if d.get('experiment') != '005' or d['source_commit']!=SOURCE_COMMIT or d['synthetic_only'] is not True:
            raise ValueError('wrong source identity')
        if d['sizes']!=SIZES or d['threads']!=2 or len(d['cpu_affinity'])!=2:
            raise ValueError('wrong fixture or threading policy')
        if d['track'] in fixtures and fixtures[d['track']]!=d['fixture_sha256']:
            raise ValueError('fixture changed within track')
        fixtures[d['track']]=d['fixture_sha256']
        if source_hashes is not None and d['source_sha256']!=source_hashes:
            raise ValueError('source hashes changed during grid')
        source_hashes=d['source_sha256']
        if set(run['metrics'])!=set(COHORTS):
            raise ValueError('missing or unexpected cohort')
        if run['arm']!='char_tfidf_lr':
            if run['epochs']!=20 or run['optimizer_steps']!=180 or run['parameters']!=23468:
                raise ValueError('neural training policy mismatch')
            if len(run['epoch_losses'])!=20 or any(not math.isfinite(v) for v in run['epoch_losses']):
                raise ValueError('epoch loss invalid')
            aux=run['arm'] in ('all_positive','all_shuffled')
            if aux!=(run['paired_steps']>0 and run['training_pair_count']>0):
                raise ValueError('invalid pair supervision support')
        for cohort,values in run['metrics'].items():
            if values['n']!=SIZES[cohort] or values['n']!=sum(values['by_component_count'][str(k)]['n'] for k in (2,3,4)):
                raise ValueError('denominator mismatch')
            if values['correct']!=sum(values['by_component_count'][str(k)]['correct'] for k in (2,3,4)):
                raise ValueError('correct-count mismatch')
            for cell in (values, *(values['by_component_count'][str(k)] for k in (2,3,4))):
                n,correct,loss=cell['n'],cell['correct'],cell['log_loss_sum']
                if n<=0 or type(correct) is not int or not 0<=correct<=n:
                    raise ValueError('invalid hit count')
                if not math.isfinite(loss) or loss<0 or abs(cell['accuracy']-correct/n)>1e-10 or abs(cell['log_loss']-loss/n)>1e-10:
                    raise ValueError('invalid accuracy or loss')
            if abs(values['log_loss_sum']-sum(values['by_component_count'][str(k)]['log_loss_sum'] for k in (2,3,4)))>1e-8:
                raise ValueError('component-count loss mismatch')
        metrics={cohort:{'n':v['n'],'correct':v['correct'],'log_loss_sum':v['log_loss_sum'],
                         'by_component_count':{k:{'n':x['n'],'correct':x['correct'],'log_loss_sum':x['log_loss_sum']}
                                               for k,x in v['by_component_count'].items()}}
                 for cohort,v in run['metrics'].items()}
        seen[key]={'track':key[0],'arm':key[1],'seed':key[2],
                   'filename':path.name,'sha256':hashlib.sha256(raw).hexdigest(),
                   'params':run.get('parameters'),'steps':run.get('optimizer_steps'),
                   'training_seconds':run.get('training_seconds'),
                   'paired_steps':run.get('paired_steps'),
                   'training_pair_count':run.get('training_pair_count'),
                   'epoch_loss_last':run.get('epoch_losses', [None])[-1],
                   'metrics':metrics}
    if set(seen)!=expected:
        raise ValueError(f'incomplete grid: {len(seen)}/32')
    # Compare receipt claims with the exact source files actually present at
    # review time, not only against other mutually consistent claims.
    checked_sources = {'benchmark.py':ROOT/'benchmark.py',
                       'fixture.py':ROOT/'fixture.py',
                       'components.py':ROOT.parents[1]/'src/tokenizer_engine/components.py'}
    if set(source_hashes) != set(checked_sources):
        raise ValueError('incomplete source inventory')
    for name, location in checked_sources.items():
        if hashlib.sha256(location.read_bytes()).hexdigest() != source_hashes[name]:
            raise ValueError('recorded model source hash does not match local bytes')
    aggregates={}
    for t in TRACKS:
        aggregates[t]={}
        for arm in ARMS:
            subset=[seen[t,arm,s] for s in ((0,) if arm=='char_tfidf_lr' else SEEDS)]
            scores={}
            for cohort in COHORTS:
                values=[r['metrics'][cohort] for r in subset]
                scores[cohort]={'n_per_fit':values[0]['n'],
                                'mean_accuracy':statistics.mean(v['correct']/v['n'] for v in values),
                                'mean_log_loss':statistics.mean(v['log_loss_sum']/v['n'] for v in values),
                                'per_count_mean_accuracy':{str(k):statistics.mean(v['by_component_count'][str(k)]['correct']/v['by_component_count'][str(k)]['n'] for v in values) for k in (2,3,4)}}
            aggregates[t][arm]=scores
    return {'experiment':'005','synthetic_only':True,'source_commit':SOURCE_COMMIT,
            'source_sha256':source_hashes,'fixture_sha256':fixtures,
            'fit_count':len(seen),'neural_fits':30,'lr_fits':2,
            'seeds':list(SEEDS),'tracks':list(TRACKS),'arms':list(ARMS),
            'uniform_loss_reference':math.log(12),
            'metrics_by_run':[seen[key] for key in sorted(seen)],
            'aggregates':aggregates,
            'limits':['Synthetic authored class cues: not real Swedish semantic understanding.',
                      'Oracle construction boundaries supplied to all neural arms: no boundary inference measured.',
                      'Three seeds reuse the same 36 unique both-unseen words per track.',
                      'All models saturate the cued-track both-unseen classification; no accuracy advantage established.',
                      'No external semantic source means opaque unseen labels are unidentifiable.',
                      'Source data not independently licensed or publisher-verified because all sources are authored fictional fixtures.',
                      'CPU pair differs across some cued runs; training times are not comparable.']}


def report(s):
    out=['# Experiment 005 — all-component pooling and component pair supervision',
         '', '**32/32 preregistered fits completed:** 5 neural models × 3 seeds × 2 tracks, plus 2 deterministic TF-IDF/LR fits.',
         'All neural heads allocate 23,468 parameters and use 20 epochs, 180 optimizer steps per fit. Source was frozen before fitting.',
         '', '| Track | Model | Clean recombination | Unseen modifier | Unseen head | Both unseen | Both-unseen log loss ↓ |',
         '| --- | --- | ---: | ---: | ---: | ---: | ---: |']
    labels={'char_tfidf_lr':'Character TF-IDF/LR','global':'Global pooling',
            'ends':'First + last components','all':'All components',
            'all_positive':'All + true component pairs','all_shuffled':'All + shuffled pairs (negative control)'}
    for track in TRACKS:
        for arm in ARMS:
            d=s['aggregates'][track][arm]
            out.append('| '+track+' | '+labels[arm]+' | '+' | '.join(
                f"{100*d[k]['mean_accuracy']:.2f}%" for k in ('test_recombination','test_modifier','test_head','test_both'))+
                f" | {d['test_both']['mean_log_loss']:.4f} |")
    out.extend(['', '### Opaque both-unseen accuracy by component count', '',
                '| Model | 2 parts (n=12) | 3 parts (n=12) | 4 parts (n=12) |',
                '| --- | ---: | ---: | ---: |'])
    for arm in ARMS:
        v=s['aggregates']['opaque'][arm]['test_both']['per_count_mean_accuracy']
        out.append('| '+labels[arm]+' | '+' | '.join(f'{100*v[str(k)]:.2f}%' for k in (2,3,4))+' |')
    out.extend(['', '## Interpretation', '',
                'All cued-track models reach 100% on clean recombination and both-unseen accuracy, so a head-to-head accuracy advantage is **not established**. The cued fixture contains overt class-relevant spelling prefixes and is deliberately easy.',
                '', 'In opaque-track both-unseen cases, every model remains near the 8.33% random-guess reference, or below it. Neural probability scores are often much worse than a uniform 12-class log-loss reference (ln(12) ≈ 2.4849).',
                '', 'Pair-supervision did not fix the opaque unseen-component problem. Wrongly paired components are retained as a negative control; neither positive nor shuffled auxiliaries justify model promotion.',
                '', 'For 3–4 component words, the all-component primitive retains interior spans, but this experiment does **not** show that retaining them improves classification over first/last pooling. It is an implementational capability with independently checked gradients.',
                '', 'The component segmentation is an **oracle provided by the synthetic fixture** even at test. Real-world segmentation errors, real morphological meaning, and causal language-model behavior are untested.',
                '', '## Evidence and reproducibility', '',
                '- [Cohort-level metrics, 32 per-run both-unseen counts and SHA-256 receipt index](summary_005.json). Full per-cohort per-run totals remain in the raw archive.',
                '- [Frozen pre-fit protocol](PROTOCOL_005.md).',
                '- [Deterministic fixture](fixture.py), [benchmark runner](benchmark.py), and local mathematical/fixture tests.',
                "- The 32 synthetic raw JSON receipts are preserved in an external deterministic `exp005.tar.xz` archive delivered with the experiment handoff; this PR does **not** contain that binary archive. Each raw receipt's SHA-256 is recorded in the index. No model checkpoints or private corpora are included.",
                '- Some cued runs used CPU cores 0–1 while later runs used cores 2–3; every run used exactly two cores. Wall times are retained but no speedup is claimed.',
                '- No hosted GitHub Actions were used. This is not a full release qualification or an improvement over established tokenizers.',
                '', '## Follow-up question', '',
                'Next experiment should move from oracle boundaries to learned or external-compound-teacher boundaries and use **independently sourced real Swedish compounds** with rights, full-source deduplication and a dictionary-disjoint holdout. The cued task needs harder legitimate uncertainty; do not modify this consumed test dataset.',
                ''])
    return '\n'.join(out)


if __name__ == '__main__':
    s=audit(ROOT/'receipts')
    (ROOT/'summary_005_full.json').write_text(json.dumps(s,sort_keys=True,ensure_ascii=True,separators=(',',':'))+'\n')
    (ROOT/'RESULTS_005.md').write_text(report(s))
    print(json.dumps({'fit_count':s['fit_count'], 'source_commit':s['source_commit']}))
