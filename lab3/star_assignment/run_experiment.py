"""Compare binary-equivalent tight and loose big-M formulations of lab 3."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import platform
from statistics import median
import sys

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))
from model import load_data, solve
from verify import check_plan, enumerate_optimum


def save_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def save_csv(path, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def run(data_path, output, repeats=10):
    if repeats < 1:
        raise ValueError('repeats must be positive')
    output.mkdir(parents=True, exist_ok=True)
    (output/'logs').mkdir(exist_ok=True)
    (output/'models').mkdir(exist_ok=True)
    data = load_data(data_path)
    exact = enumerate_optimum(data)
    if not exact['feasible']:
        raise ValueError('Base instance must be feasible')
    values = [1., 10., 1000., 1e6]
    # Warm up both solver modes for every formulation. Do not count these calls.
    for big_m in values:
        for relax in [False, True]:
            solve(data, big_m=big_m, relax=relax)
    measurements = []; plans = {}
    for repeat in range(repeats):
        # Alternate order to reduce systematic first/last-run effects.
        for big_m in values if repeat % 2 == 0 else values[::-1]:
            for relax in [False, True] if repeat % 2 == 0 else [True, False]:
                mode = 'lp' if relax else 'milp'
                tag = f'M{int(big_m)}_{mode}_{repeat+1:02}'
                result = solve(data, big_m=big_m, relax=relax,
                               log_path=output/'logs'/f'{tag}.log',
                               lp_path=output/'models'/f'M{int(big_m)}_{mode}.lp' if repeat == 0 else None)
                if not result['optimal'] or not result['has_plan']:
                    raise RuntimeError(f'{tag}: {result["status"]}')
                check = check_plan(data, result['x'], result['objective'], relax=relax, big_m=big_m)
                if not check['passed']:
                    raise RuntimeError(f'{tag}: failed independent check')
                if not relax and abs(result['objective']-exact['objective']) > 1e-7:
                    raise RuntimeError(f'{tag}: objective disagrees with enumeration')
                measurements.append({'M': big_m, 'mode': mode, 'repeat': repeat+1,
                                     'status': result['status'], 'objective': result['objective'],
                                     'seconds': result['seconds'], 'nodes': result['mip_nodes'],
                                     'mip_gap': result['mip_gap'], 'simplex_iterations': result['simplex_iterations'],
                                     'check_passed': check['passed'], 'log': f'logs/{tag}.log'})
                if repeat == 0:
                    plans[f'M{int(big_m)}_{mode}'] = {'result': result, 'check': check}
    summary = []
    for big_m in values:
        mip = [r for r in measurements if r['M']==big_m and r['mode']=='milp']
        lp = [r for r in measurements if r['M']==big_m and r['mode']=='lp']
        assert len({r['objective'] for r in mip}) == len({round(r['objective'],7) for r in lp}) == 1
        summary.append({'M': big_m, 'milp_objective': mip[0]['objective'], 'lp_objective': lp[0]['objective'],
                        'lp_integrality_gap_percent': 100*(lp[0]['objective']-mip[0]['objective'])/mip[0]['objective'],
                        'milp_median_ms': 1000*median(r['seconds'] for r in mip),
                        'milp_min_ms': 1000*min(r['seconds'] for r in mip),
                        'milp_max_ms': 1000*max(r['seconds'] for r in mip),
                        'lp_median_ms': 1000*median(r['seconds'] for r in lp),
                        'nodes_min': min(r['nodes'] for r in mip), 'nodes_max': max(r['nodes'] for r in mip),
                        'final_mip_gap_max': max(r['mip_gap'] for r in mip),
                        'lp_iterations_in_milp': mip[0]['simplex_iterations'], 'repeats': repeats})
    if any(b['lp_objective'] < a['lp_objective']-1e-7 for a,b in zip(summary,summary[1:])):
        raise RuntimeError('LP bounds should weaken as M increases')
    save_csv(output/'comparison.csv', summary)
    save_csv(output/'runs.csv', measurements)
    save_json(output/'solutions_and_checks.json', plans)
    save_json(output/'exact_certificate.json', exact)
    save_json(output/'input_snapshot.json', data)
    save_json(output/'environment.json', {
        'python': platform.python_version(), 'platform': platform.platform(),
        'highs': plans['M1_milp']['result']['highs_version'], 'repeats': repeats,
        'timing': 'perf_counter around Highs.run, excludes model construction, export and verification',
        'run_order': 'ascending M then MILP/LP on even index, descending M then LP/MILP on odd index',
        'options': {k:v for k,v in plans['M1_milp']['result']['options'].items() if k != 'log_file'},
        'source_sha256': {p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in [data_path, LAB/'model.py', LAB/'verify.py', Path(__file__)]}})
    for row in summary:
        print(f"M={row['M']:g}: MILP={row['milp_objective']:g}, LP={row['lp_objective']:.6f}, "
              f"median={row['milp_median_ms']:.3f} ms, nodes={row['nodes_min']}..{row['nodes_max']}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=LAB/'data/variant_12.json')
    parser.add_argument('--output', type=Path, default=Path(__file__).resolve().parent/'results')
    parser.add_argument('--repeats', type=int, default=10)
    args = parser.parse_args()
    run(args.data, args.output, args.repeats)
