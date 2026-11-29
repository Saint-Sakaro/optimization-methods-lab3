"""Run the complete camera-placement experiment from a saved JSON instance."""
import argparse
import csv
import json
import platform
from pathlib import Path
from statistics import median
import numpy as np
from generate_data import generate_data
from heuristic import greedy
from model import load_data, solve, apply_scenario, choose_blocked_camera
from verify import check_plan, enumerate_optimum, mandatory_budget_bound


def save_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def save_csv(path, rows):
    if not rows:
        return
    with Path(path).open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def validate_result(data, result):
    if not result['has_plan']:
        return None
    check = check_plan(data, result['x'], result['objective'], relax=result['relaxation'], big_m=result['big_m'])
    if not check['passed']:
        raise RuntimeError(f'Независимая проверка не пройдена: {check}')
    return check


def integral_gap(mip, lp):
    if mip['optimal'] and lp['optimal'] and mip['objective']:
        return 100*(lp['objective']-mip['objective'])/mip['objective']
    return None


def run(data_path, output):
    output = Path(output); output.mkdir(parents=True, exist_ok=True)
    (output/'logs').mkdir(exist_ok=True)
    (output/'models').mkdir(exist_ok=True)
    data = load_data(data_path)
    base = solve(data)
    if not base['optimal']:
        raise RuntimeError('Для выбора стрессовой площадки нужна оптимальная база')
    blocked = choose_blocked_camera(data, base)
    save_json(output/'input_snapshot.json', data)
    scenario_inputs = {}; results = {}; scenario_rows = []; camera_rows = []; point_rows = []
    for scenario in data['scenarios']:
        sid = scenario['id']; current = apply_scenario(data, scenario, blocked)
        scenario_inputs[sid] = current
        mip = solve(current, log_path=output/'logs'/f'{sid}_milp.log', lp_path=output/'models'/f'{sid}_milp.lp')
        lp = solve(current, relax=True, log_path=output/'logs'/f'{sid}_lp.log', lp_path=output/'models'/f'{sid}_lp.lp')
        mip_check = validate_result(current, mip); lp_check = validate_result(current, lp)
        exact = enumerate_optimum(current)
        if exact['feasible'] != mip['has_plan'] or (mip['has_plan'] and abs(exact['objective']-mip['objective']) > 1e-7):
            raise RuntimeError(f'HiGHS расходится с полным перебором: {sid}')
        heuristic = greedy(current)
        heuristic_check = check_plan(current, heuristic['x'], heuristic['objective']) if heuristic['feasible'] else None
        if heuristic_check and not heuristic_check['passed']:
            raise RuntimeError('Ошибка жадного плана')
        greedy_gap = 100*(mip['objective']-heuristic['objective'])/mip['objective'] if mip['optimal'] and heuristic['feasible'] else None
        results[sid] = {'name': scenario['name'], 'milp': mip, 'lp': lp, 'milp_check': mip_check,
                        'lp_check': lp_check, 'exact': exact, 'greedy': heuristic, 'greedy_check': heuristic_check,
                        'integrality_gap_percent': integral_gap(mip, lp), 'greedy_gap_percent': greedy_gap,
                        'mandatory_bound': mandatory_budget_bound(current)}
        scenario_rows.append({'scenario': sid, 'budget': current['budget'], 'blocked': blocked if scenario['block_base_camera'] else '',
                              'status': mip['status'], 'score_milp': mip['objective'], 'score_lp': lp['objective'],
                              'integrality_gap_percent': integral_gap(mip, lp), 'mip_gap': mip['mip_gap'],
                              'nodes': mip['mip_nodes'], 'cost': mip_check['budget_used'] if mip_check else None,
                              'selected': ', '.join(mip_check['selected_cameras']) if mip_check else None,
                              'covered_count': len(mip_check['covered_points']) if mip_check else None,
                              'greedy_feasible': heuristic['feasible'], 'greedy_score': heuristic['objective'] if heuristic['feasible'] else None,
                              'greedy_gap_percent': greedy_gap, 'milp_seconds': mip['seconds'], 'greedy_seconds': heuristic['seconds']})
        n = len(current['candidates'])
        for j, c in enumerate(current['candidates']):
            camera_rows.append({'scenario': sid, **c, 'y_milp': mip['x'][j] if mip['has_plan'] else None,
                                'y_lp': lp['x'][j] if lp['has_plan'] else None})
        for i, p in enumerate(current['points']):
            point_rows.append({'scenario': sid, **p, 'z_milp': mip['x'][n+i] if mip['has_plan'] else None,
                               'z_lp': lp['x'][n+i] if lp['has_plan'] else None})
        print(f"{sid}: {mip['status']}, MILP={mip['objective']}, LP={lp['objective']}")
    save_json(output/'scenario_inputs.json', scenario_inputs)
    save_csv(output/'scenarios.csv', scenario_rows)
    save_csv(output/'cameras.csv', camera_rows); save_csv(output/'points.csv', point_rows)
    # Repeated calls measure solver time, after a warm-up, on identical saved data.
    formulation_rows = []; formulation_runs = []; formulations = {}
    for big_m in [1., 10., 1000., 1e6]:
        tag = f'M{int(big_m)}'; modes = {}
        for relax in [False, True]:
            name = 'lp' if relax else 'milp'
            warm = solve(data, relax=relax, big_m=big_m)
            validate_result(data, warm)
            timings = []
            for repeat in range(5):
                result = solve(data, relax=relax, big_m=big_m,
                               log_path=output/'logs'/f'{tag}_{name}.log' if repeat == 0 else None,
                               lp_path=output/'models'/f'{tag}_{name}.lp' if repeat == 0 else None)
                check = validate_result(data, result)
                if not result['optimal'] or (not relax and abs(result['objective']-base['objective']) > 1e-7):
                    raise RuntimeError('Не подтверждена эквивалентность целочисленных моделей')
                timings.append(result['seconds'])
                formulation_runs.append({'M': big_m, 'mode': name, 'repeat': repeat+1, 'seconds': result['seconds'],
                                         'objective': result['objective'], 'nodes': result['mip_nodes'], 'status': result['status']})
                if repeat == 0:
                    modes[name] = {'result': result, 'check': check}
            modes[name]['median_seconds'] = median(timings)
        formulations[tag] = modes
        mip = modes['milp']['result']; lp = modes['lp']['result']
        formulation_rows.append({'M': big_m, 'milp_score': mip['objective'], 'lp_score': lp['objective'],
                                 'integrality_gap_percent': integral_gap(mip, lp), 'nodes': mip['mip_nodes'],
                                 'mip_gap': mip['mip_gap'], 'milp_median_seconds': modes['milp']['median_seconds'],
                                 'lp_median_seconds': modes['lp']['median_seconds']})
    save_csv(output/'formulation_comparison.csv', formulation_rows)
    save_csv(output/'formulation_runs.csv', formulation_runs)
    scale_rows = []; scale_runs = []; scaling = {}
    (output/'scaling_inputs').mkdir(exist_ok=True)
    for n in [10, 20, 40]:
        current = generate_data(n, round(4*n/3), 10203+1000+n, scaling=True)
        save_json(output/'scaling_inputs'/f'{n}.json', current)
        lp = solve(current, relax=True, log_path=output/'logs'/f'scale_{n}_lp.log', time_limit=10.)
        validate_result(current, lp)
        validate_result(current, solve(current, time_limit=10.))
        times = []; runs = []
        for repeat in range(5):
            result = solve(current, time_limit=10., log_path=output/'logs'/f'scale_{n}_{repeat+1}.log')
            check = validate_result(current, result)
            times.append(result['seconds']); runs.append({'result': result, 'check': check})
            scale_runs.append({'candidates': n, 'points': len(current['points']), 'repeat': repeat+1,
                               'seconds': result['seconds'], 'status': result['status'], 'objective': result['objective'],
                               'upper_bound': result['upper_bound'], 'mip_gap': result['mip_gap'], 'nodes': result['mip_nodes']})
        r = runs[0]['result']
        scale_rows.append({'candidates': n, 'points': len(current['points']), 'seed': current['instance_seed'],
                           'budget': current['budget'], 'status': r['status'], 'milp_score': r['objective'], 'lp_score': lp['objective'],
                           'integrality_gap_percent': integral_gap(r, lp), 'mip_gap_percent': 100*r['mip_gap'] if r['mip_gap'] is not None else None,
                           'nodes': r['mip_nodes'], 'median_seconds': median(times), 'min_seconds': min(times), 'max_seconds': max(times)})
        scaling[str(n)] = {'lp': lp, 'lp_check': validate_result(current, lp), 'runs': runs}
    save_csv(output/'scaling.csv', scale_rows); save_csv(output/'scaling_runs.csv', scale_runs)
    # Threshold rounding is checked as a separate, generally invalid, construction.
    rounded = np.rint(results['base']['lp']['x']).tolist()
    n = len(data['candidates']); weights = np.array([p['weight'] for p in data['points']])
    rounding = check_plan(data, rounded, float(weights @ np.array(rounded[n:])))
    environment = {'python': platform.python_version(), 'platform': platform.platform(), 'numpy': np.__version__,
                   'highs': base['highs_version'], 'repeats': 5, 'scaling_time_limit_seconds': 10,
                   'timing': 'perf_counter around Highs.run; greedy includes array creation and selection'}
    save_json(output/'environment.json', environment)
    all_results = {'blocked_camera': blocked, 'scenarios': results, 'formulations': formulations,
                   'scaling': scaling, 'rounded_lp_check': rounding}
    save_json(output/'results.json', all_results)
    save_json(output/'verification.json', {sid: {k: v for k, v in r.items() if k in ['milp_check', 'lp_check', 'exact', 'greedy_check', 'mandatory_bound']} for sid, r in results.items()})
    from reporting import make_figures, write_report
    make_figures(data, all_results, formulation_rows, scale_rows, output)
    write_report(data, all_results, scenario_rows, formulation_rows, scale_rows, environment, output)
    print(f'Отчёт: {output / "report.md"}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    root = Path(__file__).resolve().parent
    parser.add_argument('--data', type=Path, default=root/'data/variant_12.json')
    parser.add_argument('--output', type=Path, default=root/'results')
    args = parser.parse_args(); run(args.data, args.output)
