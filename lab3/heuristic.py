"""Two-stage greedy: cover mandatory points, then maximize extra score per cost."""
from time import perf_counter
import numpy as np


def greedy(data):
    start = perf_counter()
    a = np.array(data['coverage'], dtype=int)
    costs = np.array([c['cost'] for c in data['candidates']], dtype=float)
    weights = np.array([p['weight'] for p in data['points']], dtype=float)
    required = np.array([p['required'] for p in data['points']], dtype=bool)
    available = np.array([c['available'] for c in data['candidates']], dtype=bool)
    y = np.zeros(len(costs), dtype=int); covered = np.zeros(len(weights), dtype=bool)
    spending = 0.; trace = []
    for stage in ['required', 'score']:
        while True:
            missing_required = required & ~covered
            if stage == 'required' and not missing_required.any():
                break
            choices = []
            for j in range(len(costs)):
                if y[j] or not available[j] or spending+costs[j] > data['budget']+1e-9:
                    continue
                newly = (a[:, j] > 0) & ~covered
                gain = float(weights @ newly)
                required_gain = int((newly & missing_required).sum())
                if (stage == 'required' and required_gain == 0) or (stage == 'score' and gain <= 0):
                    continue
                key = (required_gain/costs[j], gain/costs[j], -j) if stage == 'required' else (gain/costs[j], gain, -j)
                choices.append((key, j, gain))
            if not choices:
                break
            _, j, gain = max(choices)
            y[j] = 1; spending += costs[j]; covered |= a[:, j] > 0
            trace.append({'stage': stage, 'camera': data['candidates'][j]['id'], 'extra_score': gain,
                          'cost': float(costs[j]), 'total_cost': spending})
        if stage == 'required' and np.any(required & ~covered):
            break
    z = covered.astype(int)
    return {'feasible': bool(not np.any(required & ~covered)), 'x': np.r_[y, z].tolist(),
            'objective': float(weights @ z), 'cost': spending, 'trace': trace,
            'seconds': perf_counter()-start}
