"""Measure the study's scale (sample, pipeline, compute, storage) from the research repository's own logs.

The annotated edition's scale cards quote these numbers. None of them is in the thesis, so the cards cite
print/scale_facts.json, and verify_annotations.py recomputes it from the research root and refuses a stale copy.

Sources, all inside the research root:
  results/09_models/fit_log.json      model parts, retrains, tunings and dataset rows (de-duplicated on export;
                                      data/pipeline/09_models/fit_log.json accumulates runs and must not be used)
  data/pipeline*/_state/*.json        seconds of the most recent run of each pipeline stage
  data/pipeline*_sweep/sweep_log.json one entry per sweep variant with its seconds; the exported copies under
                                      results/ predate the size-stratified permutations, so the data copies are read
  src/                                code size; git for the commit count

Times are summed per run, not wall-clock: sweep variants ran several at a time, so the calendar time was shorter.
Each log keeps only the latest run of a stage or variant, so earlier runs that were redone are not counted.

Usage: python scripts/scale_facts.py --research-root PATH [--write]
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'print/scale_facts.json'
SWEEPS = {'市場基準': 'pipeline_sweep', '產業基準': 'pipeline_sector_sweep',
          '配置基準（初版）': 'pipeline_alloc_sweep', '配置基準（修正版）': 'pipeline_alloc_v2_sweep'}
BASES = {'市場基準': 'pipeline', '產業基準': 'pipeline_sector',
         '配置基準（初版）': 'pipeline_alloc', '配置基準（修正版）': 'pipeline_alloc_v2'}


def tree_bytes(p):
    total = 0
    for dp, _, fs in os.walk(p):
        for f in fs:
            fp = os.path.join(dp, f)
            if not os.path.islink(fp):
                total += os.path.getsize(fp)
    return total


def compute(rr, rev=None):
    data = rr / 'data'
    fit = json.loads((rr / 'results/09_models/fit_log.json').read_text())['parts']
    assert len({p['part'] for p in fit}) == len(fit), 'fit_log parts not unique'
    rows, specs, models = {}, set(), set()
    for p in fit:
        k = p['part'].split('_')
        specs.add('_'.join(k[2:-1])); models.add(k[-1])
        rows['_'.join(p['part'].split('_')[:2])] = p['rows']
    assert len(rows) == 8, rows
    assert len(fit) == len(rows) * len(specs) * len(models), (len(fit), specs, models)

    sweeps, sweep_s, variants, perms, cperms = {}, 0.0, 0, 0, 0
    for name, d in SWEEPS.items():
        log = json.loads((data / d / 'sweep_log.json').read_text())
        names = [v['variant'] for v in log]
        assert len(set(names)) == len(names), f'{d}: duplicate variants'
        # fullmatch, not startswith: the weighting variant "permuted" would otherwise count as a placebo draw.
        n_perm = sum(1 for n in names if re.fullmatch(r'perm\d+', n))
        n_cperm = sum(1 for n in names if re.fullmatch(r'cperm\d+', n))
        s = sum(v['seconds'] for v in log)
        sweeps[name] = {'variants': len(log), 'perm': n_perm, 'cperm': n_cperm, 'hours': round(s / 3600, 1)}
        sweep_s += s; variants += len(log); perms += n_perm; cperms += n_cperm

    bases, base_s = {}, 0.0
    for name, d in BASES.items():
        st = [json.loads(f.read_text()) for f in sorted((data / d / '_state').glob('*.json'))]
        s = sum(x['seconds'] for x in st)
        bases[name] = {'stages': len(st), 'hours': round(s / 3600, 1)}
        base_s += s
    main = {f.stem: json.loads(f.read_text())['seconds'] for f in (data / 'pipeline/_state').glob('*.json')}

    dirs = [data / d for d in list(BASES.values()) + list(SWEEPS.values())]
    out_b = sum(tree_bytes(d) for d in dirs)
    all_b = tree_bytes(data)
    git = lambda *a: subprocess.run(['git', '-C', str(rr), *a], capture_output=True, text=True, check=True).stdout.strip()
    # Code size and commit count are read at `rev` when one is given: the cards quote the repository as it
    # stood when the poster was printed, and a live count would go stale with every later commit.
    head = rev or 'HEAD'
    if rev:
        py = [f for f in git('ls-tree', '-r', '--name-only', rev, '--', 'src').splitlines() if f.endswith('.py')]
        lines = sum(len(git('show', f'{rev}:{f}').splitlines()) for f in py)
    else:
        py = [p for p in (rr / 'src').rglob('*.py') if '__pycache__' not in p.parts]
        lines = sum(len(p.read_text(encoding='utf-8').splitlines()) for p in py)
    total_h = (sweep_s + base_s) / 3600
    return {
        'model_parts': len(fit), 'specs': len(specs), 'models': len(models),
        'industries': len({k.split('_')[0] for k in rows}), 'horizons': len({k.split('_')[1] for k in rows}),
        'retrains': sum(p['retrains'] for p in fit),
        'tunings': sum(p.get('n_tuned', 0) for p in fit),
        'retrains_per_part': sorted({p['retrains'] for p in fit}),
        'rows_semi_H5': rows['半導體業_H5'], 'rows_fin_H5': rows['金融保險業_H5'],
        'rows_all_datasets': sum(rows.values()),
        'stages': len(main),
        'main_hours': round(sum(main.values()) / 3600, 1),
        'main_models_hours': round(main['models'] / 3600, 1),
        'main_gat_hours': round(main['gat'] / 3600, 1),
        'sweeps': sweeps, 'sweep_variants': variants, 'placebo_draws': perms, 'size_stratified_draws': cperms,
        'other_variants': variants - perms - cperms,
        'sweep_hours': round(sweep_s / 3600), 'bases': bases, 'base_hours': round(base_s / 3600, 1),
        'total_hours': round(total_h), 'total_days': round(total_h / 24),
        'pipeline_output_gb': round(out_b / 1e9), 'data_total_gb': round(all_b / 1e9),
        'src_py_files': len(py), 'src_py_lines': lines,
        'commits': int(git('rev-list', '--count', head)),
        'first_commit': git('log', '--reverse', '--format=%ad', '--date=short', head).splitlines()[0],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--research-root', required=True, type=Path)
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--rev', help='research-repo revision at which to count code and commits (default: the working tree)')
    a = ap.parse_args()
    f = compute(a.research_root, a.rev)
    if a.write:
        OUT.write_text(json.dumps(f, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(json.dumps(f, ensure_ascii=False, indent=1))
    if not a.write and json.loads(OUT.read_text(encoding='utf-8')) != f:
        sys.exit('print/scale_facts.json is stale; rerun with --write')


if __name__ == '__main__':
    main()
