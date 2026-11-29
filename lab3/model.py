"""HiGHS binary coverage models and their continuous relaxations."""
import copy
import json
from pathlib import Path
from time import perf_counter
import highspy
import numpy as np


def load_data(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    validate_data(data)
    return data


def validate_data(data):
    candidates, points = data['candidates'], data['points']
    if not candidates or not points:
        raise ValueError('Пустой список площадок или точек')
    for values in [candidates, points]:
        ids = [v['id'] for v in values]
        if len(ids) != len(set(ids)):
            raise ValueError('Повторяющийся идентификатор')
    if not np.isfinite(data['budget']) or data['budget'] < 0:
        raise ValueError('Некорректный бюджет')
    for candidate in candidates:
        if not np.isfinite([candidate[k] for k in ['x', 'y', 'radius', 'cost']]).all():
            raise ValueError('Нечисловые параметры площадки')
        if candidate['radius'] <= 0 or candidate['cost'] <= 0 or not isinstance(candidate['available'], bool):
            raise ValueError('Некорректные параметры площадки')
    for point in points:
        if not np.isfinite([point[k] for k in ['x', 'y', 'weight']]).all() or point['weight'] <= 0:
            raise ValueError('Некорректные параметры точки')
    coverage = np.array(data['coverage'])
    if coverage.shape != (len(points), len(candidates)) or not np.isin(coverage, [0, 1]).all():
        raise ValueError('Некорректная матрица покрытия')
    xy = np.array([[c['x'], c['y']] for c in candidates])
    pxy = np.array([[p['x'], p['y']] for p in points])
    radii = np.array([c['radius'] for c in candidates])
    geometric = (((pxy[:, None, :]-xy[None, :, :])**2).sum(axis=2) <= radii[None, :]**2).astype(int)
    if not np.array_equal(coverage, geometric):
        raise ValueError('Матрица покрытия расходится с координатами и радиусами')


def apply_scenario(data, scenario, blocked_camera):
    result = copy.deepcopy(data)
    factor = scenario['budget_factor']
    if not np.isfinite(factor) or factor < 0:
        raise ValueError('Неверный коэффициент бюджета')
    result['budget'] = float(data['budget']*factor)
    if scenario['block_base_camera']:
        for camera in result['candidates']:
            if camera['id'] == blocked_camera:
                camera['available'] = False
    return result


def choose_blocked_camera(data, result):
    n = len(data['candidates'])
    selected = [j for j in range(n) if result['x'][j] > .5]
    coverage = np.array(data['coverage'])
    weights = np.array([p['weight'] for p in data['points']])
    # Largest sum of priorities visible from a selected camera; ties by ID order.
    j = max(selected, key=lambda j: (float(weights @ coverage[:, j]), -j))
    return data['candidates'][j]['id']


def require_ok(status):
    if status != highspy.HighsStatus.kOk:
        raise RuntimeError(f'Ошибка API HiGHS: {status}')


def solve(data, *, relax=False, big_m=1., time_limit=30., log_path=None, lp_path=None):
    if not np.isfinite(big_m) or big_m < 1:
        raise ValueError('Для выбранного импликативного ограничения необходимо M>=1')
    candidates, points = data['candidates'], data['points']
    n, m = len(candidates), len(points)
    a = np.array(data['coverage'], dtype=float)
    costs = np.array([c['cost'] for c in candidates], dtype=float)
    weights = np.array([p['weight'] for p in points], dtype=float)
    h = highspy.Highs()
    options = {'presolve': 'on', 'threads': 1, 'random_seed': 10203, 'time_limit': float(time_limit),
               'primal_feasibility_tolerance': 1e-9, 'dual_feasibility_tolerance': 1e-9,
               'mip_feasibility_tolerance': 1e-9, 'mip_rel_gap': 0., 'mip_abs_gap': 0.,
               'output_flag': bool(log_path), 'log_to_console': False}
    if relax:
        options.update(solver='simplex', simplex_strategy=1)
    if log_path:
        log_path = Path(log_path); log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text('', encoding='utf-8'); options['log_file'] = str(log_path)
    for k, v in options.items():
        require_ok(h.setOptionValue(k, v))
    for j, camera in enumerate(candidates):
        require_ok(h.addCol(0., 0., 1. if camera['available'] else 0., 0, [], []))
        require_ok(h.passColName(j, camera['id']))
        if not relax:
            require_ok(h.changeColIntegrality(j, highspy.HighsVarType.kInteger))
    for i, point in enumerate(points):
        require_ok(h.addCol(float(-weights[i]), 1. if point['required'] else 0., 1., 0, [], []))
        require_ok(h.passColName(n+i, 'z_'+point['id']))
        if not relax:
            require_ok(h.changeColIntegrality(n+i, highspy.HighsVarType.kInteger))
    require_ok(h.addRow(-highspy.kHighsInf, float(data['budget']), n, np.arange(n, dtype=np.int32), costs))
    require_ok(h.passRowName(0, 'budget'))
    for i, point in enumerate(points):
        indices = np.flatnonzero(a[i]).astype(np.int32)
        idx = np.append(indices, n+i).astype(np.int32)
        # z_i=1 -> S_i>=1: S_i-M*z_i >= 1-M. The smallest valid M is 1.
        values = np.append(a[i, indices], -big_m)
        require_ok(h.addRow(float(1-big_m), highspy.kHighsInf, len(idx), idx, values))
        require_ok(h.passRowName(1+2*i, 'coverage_'+point['id']))
        # z_i=0 -> S_i=0; d_i=sum_j a_ij is the tight reverse-link constant.
        values = np.append(a[i, indices], -float(a[i].sum()))
        require_ok(h.addRow(-highspy.kHighsInf, 0., len(idx), idx, values))
        require_ok(h.passRowName(2+2*i, 'reverse_'+point['id']))
    if lp_path:
        require_ok(h.writeModel(str(lp_path)))
    start = perf_counter(); require_ok(h.run()); elapsed = perf_counter()-start
    info = h.getInfo(); status = h.getModelStatus(); solution = h.getSolution()
    feasible = bool(solution.value_valid and info.primal_solution_status == highspy.kSolutionStatusFeasible)
    optimal = status == highspy.HighsModelStatus.kOptimal
    def finite(v):
        return float(v) if np.isfinite(v) else None
    result = {'status': h.modelStatusToString(status), 'optimal': optimal, 'has_plan': feasible,
              'relaxation': relax, 'big_m': float(big_m), 'seconds': elapsed,
              'highs_version': h.version(), 'options': options, 'x': None, 'objective': None,
              'upper_bound': None, 'mip_gap': None, 'mip_nodes': None,
              'simplex_iterations': info.simplex_iteration_count, 'columns': n+m, 'rows': 1+2*m}
    if feasible:
        result.update(x=list(solution.col_value), objective=float(-h.getObjectiveValue()))
    if relax:
        if optimal:
            result['upper_bound'] = result['objective']
    else:
        result.update(upper_bound=finite(-info.mip_dual_bound), mip_gap=finite(info.mip_gap),
                      mip_nodes=int(info.mip_node_count))
    return result
