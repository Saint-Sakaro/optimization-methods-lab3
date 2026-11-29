"""Independent checks and exact enumeration; NumPy only, no solver objects."""
from functools import lru_cache
import numpy as np

TOLERANCE = 1e-7


def raw_arrays(data):
    sites = np.array([[c['x'], c['y']] for c in data['candidates']], dtype=float)
    points = np.array([[p['x'], p['y']] for p in data['points']], dtype=float)
    radii = np.array([c['radius'] for c in data['candidates']], dtype=float)
    a = (((points[:, None, :]-sites[None, :, :])**2).sum(axis=2) <= radii[None, :]**2).astype(int)
    costs = np.array([c['cost'] for c in data['candidates']], dtype=float)
    weights = np.array([p['weight'] for p in data['points']], dtype=float)
    available = np.array([c['available'] for c in data['candidates']], dtype=bool)
    required = np.array([p['required'] for p in data['points']], dtype=bool)
    return a, costs, weights, available, required


def check_plan(data, vector, reported_objective, *, relax=False, big_m=1., tolerance=TOLERANCE):
    a, costs, weights, available, required = raw_arrays(data)
    n, m = len(costs), len(weights)
    x = np.asarray(vector, dtype=float)
    if x.shape != (n+m,) or not np.isfinite(x).all() or not np.isfinite(reported_objective):
        return {'passed': False, 'reason': 'Неверная размерность или нечисловое значение'}
    y, z = x[:n], x[n:]
    incidence = a @ y
    # Evaluate every family independently from the model constructor.
    budget_used = float(costs @ y)
    lower = np.r_[np.zeros(n), required.astype(float)]
    upper = np.r_[available.astype(float), np.ones(m)]
    violations = {
        'bounds': max(0., float(np.max(lower-x)), float(np.max(x-upper))),
        'budget': max(0., budget_used-data['budget']),
        'big_m_forward': max(0., float(np.max(1-big_m-(incidence-big_m*z)))),
        'reverse_link': max(0., float(np.max(incidence-a.sum(axis=1)*z)))}
    integer_error = float(np.max(np.abs(x-np.rint(x))))
    objective = float(weights @ z)
    objective_error = abs(objective-reported_objective)
    semantic_error = None
    if not relax:
        physical_coverage = (a @ np.rint(y).astype(int) > 0).astype(int)
        semantic_error = float(np.max(np.abs(z-physical_coverage)))
    max_violation = max(violations.values())
    passed = (max_violation <= tolerance and objective_error <= tolerance
              and (relax or (integer_error <= tolerance and semantic_error <= tolerance)))
    result = {'passed': bool(passed), 'tolerance': tolerance, 'relaxation': relax, 'big_m': float(big_m),
              'violations': violations, 'max_constraint_violation': max_violation,
              'max_integer_deviation': integer_error, 'physical_coverage_error': semantic_error,
              'objective_recomputed': objective, 'objective_error': objective_error,
              'budget_used': budget_used, 'budget_slack': data['budget']-budget_used,
              'coverage_incidence': incidence.tolist()}
    if not relax:
        rounded = np.rint(y).astype(int)
        result.update(selected_cameras=[c['id'] for j, c in enumerate(data['candidates']) if rounded[j]],
                      covered_points=[p['id'] for i, p in enumerate(data['points']) if physical_coverage[i]],
                      uncovered_points=[p['id'] for i, p in enumerate(data['points']) if not physical_coverage[i]],
                      physically_covered_score=float(weights @ physical_coverage))
    return result


@lru_cache(maxsize=4)
def binary_masks(n):
    if n > 20:
        raise ValueError('Полный перебор ограничен 20 кандидатами')
    return ((np.arange(1 << n, dtype=np.uint32)[:, None] >> np.arange(n, dtype=np.uint32)) & 1).astype(np.int8)


def enumerate_optimum(data):
    """Exact enumeration of all site subsets, independent of big-M and HiGHS."""
    a, costs, weights, available, required = raw_arrays(data)
    masks = binary_masks(len(costs))
    cover = masks @ a.T > 0
    spending = masks @ costs
    available_ok = (masks[:, ~available].sum(axis=1) == 0)
    mandatory_ok = cover[:, required].all(axis=1)
    physical_ok = available_ok & mandatory_ok
    minimum_budget = float(spending[physical_ok].min()) if physical_ok.any() else None
    valid = physical_ok & (spending <= data['budget']+TOLERANCE)
    if not valid.any():
        return {'feasible': False, 'proved_by_exhaustive_enumeration': True, 'subsets_checked': len(masks),
                'minimum_required_budget': minimum_budget, 'objective': None, 'x': None}
    scores = cover @ weights
    optimum = float(scores[valid].max())
    opt_indices = np.flatnonzero(valid & (np.abs(scores-optimum) <= TOLERANCE))
    chosen = min(opt_indices, key=lambda j: (spending[j], j))
    vector = np.r_[masks[chosen], cover[chosen].astype(int)]
    return {'feasible': True, 'proved_by_exhaustive_enumeration': True, 'subsets_checked': len(masks),
            'minimum_required_budget': minimum_budget, 'objective': optimum,
            'number_of_optimal_camera_sets': len(opt_indices), 'x': vector.tolist(),
            'least_cost_of_optimal_sets': float(spending[opt_indices].min())}


def mandatory_budget_bound(data):
    """Elementary lower bound when mandatory points have disjoint camera sets."""
    a, costs, _, available, required = raw_arrays(data)
    sets = []
    for i in np.flatnonzero(required):
        candidates = set(np.flatnonzero((a[i] > 0) & available))
        if not candidates:
            return {'proved_infeasible': True, 'uncoverable_point': data['points'][i]['id']}
        sets.append(candidates)
    disjoint = all(not sets[i] & sets[j] for i in range(len(sets)) for j in range(i+1, len(sets)))
    bound = float(sum(min(costs[list(s)]) for s in sets)) if disjoint else None
    return {'disjoint_required_sets': disjoint, 'budget_lower_bound': bound,
            'available_sets': [[data['candidates'][j]['id'] for j in sorted(s)] for s in sets],
            'proved_infeasible': bool(bound is not None and bound > data['budget']+TOLERANCE)}
