"""Reproducible campus maximum-coverage instances, seed 10203."""
import argparse
import json
from pathlib import Path
import numpy as np


def generate_data(n_candidates=15, n_points=20, seed=10203, *, scaling=False):
    rng = np.random.Generator(np.random.PCG64(seed))
    if not scaling:
        if (n_candidates, n_points) != (15, 20):
            raise ValueError('Основной вариант содержит 15 площадок и 20 точек')
        points = np.array([(x, y) for y in [12, 37, 62, 87] for x in [10, 30, 50, 70, 90]], dtype=float)
        points = np.round(points + rng.uniform(-3, 3, points.shape), 2)
        sites = np.array([(x, y) for y in [15, 50, 85] for x in [10, 30, 50, 70, 90]], dtype=float)
        sites = np.round(sites + rng.uniform(-4, 4, sites.shape), 2)
        side = 100.
    else:
        side = 100 * np.sqrt(n_candidates / 15)
        sites = np.round(rng.uniform(5, side-5, (n_candidates, 2)), 2)
        anchors = rng.integers(0, n_candidates, n_points)
        angles = rng.uniform(0, 2*np.pi, n_points)
        distances = rng.uniform(3, 20, n_points)
        points = sites[anchors] + distances[:, None]*np.column_stack([np.cos(angles), np.sin(angles)])
        points = np.round(np.clip(points, 0, side), 2)
    radii = np.round(rng.uniform(27, 34, n_candidates), 2)
    costs = rng.integers(8, 17, n_candidates)
    weights = rng.integers(2, 11, n_points)
    coverage = ((points[:, None, :]-sites[None, :, :])**2).sum(axis=2) <= radii[None, :]**2
    if not coverage.any(axis=1).all():
        raise ValueError('Сгенерирована точка без возможного наблюдения')
    budget = round(.22*float(costs.sum()), 2) if scaling else 42.
    critical = {0, n_points-1}
    return {
        'student': {'name': 'Белов Фёдор Павлович', 'group': 'Б24-527', 'N': 3,
                    'Q': 2, 'Y': 26, 'variant': 12, 'seed': 10203},
        'instance_seed': seed, 'budget': budget, 'side_m': float(side),
        'units': {'coordinates': 'м', 'installation_cost': 'у. е.', 'weight': 'баллы приоритета'},
        'generator': {'kind': 'random_anchored_scaling' if scaling else 'jittered_grid',
                      'rng': 'NumPy PCG64', 'point_jitter_m': [-3, 3], 'site_jitter_m': [-4, 4],
                      'radius_range_m': [27, 34], 'cost_integer_range_inclusive': [8, 16],
                      'weight_integer_range_inclusive': [2, 10],
                      'scaling_budget_fraction': .22, 'scaling_anchor_offset_range_m': [3, 20]},
        'candidates': [{'id': f'C{j+1:02}', 'x': float(p[0]), 'y': float(p[1]),
                        'radius': float(radii[j]), 'cost': int(costs[j]), 'available': True}
                       for j, p in enumerate(sites)],
        'points': [{'id': f'P{i+1:02}', 'x': float(p[0]), 'y': float(p[1]),
                    'weight': int(weights[i]), 'required': i in critical}
                   for i, p in enumerate(points)],
        'coverage': coverage.astype(int).tolist(),
        'scenarios': [
            {'id': 'base', 'name': 'Базовый', 'budget_factor': 1., 'block_base_camera': False},
            {'id': 'deficit', 'name': 'Бюджет −20%', 'budget_factor': .8, 'block_base_camera': False},
            {'id': 'stress', 'name': 'Бюджет −30% и отказ площадки', 'budget_factor': .7, 'block_base_camera': True},
            {'id': 'shortage', 'name': 'Аварийный бюджет 10', 'budget_factor': 10/42, 'block_base_camera': False}]
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path(__file__).parent/'data/variant_12.json')
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(generate_data(), ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(args.output)
