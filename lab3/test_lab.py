"""Analytic examples, independent certificates and regression checks."""
import copy
import json
from pathlib import Path
import unittest
import numpy as np
from generate_data import generate_data
from heuristic import greedy
from model import load_data, solve, validate_data, apply_scenario, choose_blocked_camera
from verify import check_plan, enumerate_optimum, mandatory_budget_bound, raw_arrays, binary_masks

ROOT = Path(__file__).resolve().parent


def independent_cameras():
    return {'budget': 4., 'candidates': [
        {'id': f'C{j}', 'x': float(100*j), 'y': 0., 'radius': 1., 'cost': cost, 'available': True}
        for j,cost in enumerate([3,2,2])], 'points': [
        {'id': f'P{i}', 'x': float(100*i), 'y': 0., 'weight': weight, 'required': False}
        for i,weight in enumerate([5,3,3])], 'coverage': np.eye(3,dtype=int).tolist()}


class LabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_data(ROOT/'data/variant_12.json')
        cls.base = solve(cls.data)

    def test_generation_matches_saved_data(self):
        self.assertEqual(self.data, generate_data())
        self.assertEqual(self.data['student']['variant'], 12)
        self.assertEqual(self.data['instance_seed'], 10203)

    def test_base_independent_optimum(self):
        r = self.base; check = check_plan(self.data, r['x'],r['objective'])
        self.assertTrue(check['passed']); self.assertEqual(r['status'],'Optimal')
        self.assertEqual(r['objective'],99.); self.assertEqual(check['budget_used'],39.)
        self.assertEqual(check['selected_cameras'], ['C02','C05','C14'])
        exact = enumerate_optimum(self.data)
        self.assertEqual(exact['objective'],99.); self.assertEqual(exact['number_of_optimal_camera_sets'],1)
        self.assertEqual(exact['subsets_checked'],32768)

    def test_relaxation_bound(self):
        r = solve(self.data,relax=True)
        self.assertAlmostEqual(r['objective'],105.)
        self.assertTrue(check_plan(self.data,r['x'],r['objective'],relax=True)['passed'])
        self.assertFalse(check_plan(self.data,r['x'],r['objective'])['passed'])
        self.assertGreater(r['objective'],self.base['objective'])

    def test_scenarios_and_exact_certificates(self):
        blocked = choose_blocked_camera(self.data,self.base); self.assertEqual(blocked,'C02')
        scores = {'base':99.,'deficit':65.,'stress':45.,'shortage':None}
        for s in self.data['scenarios']:
            with self.subTest(scenario=s['id']):
                d = apply_scenario(self.data,s,blocked); r = solve(d); e = enumerate_optimum(d)
                self.assertEqual(r['objective'],scores[s['id']])
                self.assertEqual(r['has_plan'],e['feasible'])
                if r['has_plan']:
                    self.assertEqual(r['objective'],e['objective'])
                    self.assertTrue(check_plan(d,r['x'],r['objective'])['passed'])
                else:
                    self.assertEqual(r['status'],'Infeasible'); self.assertIsNone(r['x'])
                    self.assertTrue(mandatory_budget_bound(d)['proved_infeasible'])
                    self.assertEqual(e['minimum_required_budget'],28.)

    def test_big_m_equivalence_and_relaxation_weakening(self):
        bounds = []
        for M in [1,10,1000,1e6]:
            r = solve(self.data,big_m=M); lp = solve(self.data,relax=True,big_m=M)
            self.assertEqual(r['objective'],99.)
            self.assertTrue(check_plan(self.data,r['x'],r['objective'],big_m=M)['passed'])
            self.assertTrue(check_plan(self.data,lp['x'],lp['objective'],big_m=M,relax=True)['passed'])
            bounds.append(lp['objective'])
        self.assertTrue(all(b >= a-1e-7 for a,b in zip(bounds,bounds[1:])))
        self.assertGreater(bounds[-1],122.99)
        with self.assertRaises(ValueError):
            solve(self.data,big_m=.5)

    def test_analytic_integrality_gap(self):
        # Three edge-midpoint cameras cover pairs of vertices of an equilateral triangle.
        d = {'budget':1.5, 'candidates':[
            {'id':f'C{j}', 'x':x, 'y':y, 'radius':1.01,'cost':1,'available':True}
            for j,(x,y) in enumerate([(1.,0.),(1.5,.866),(.5,.866)])],
            'points':[{'id':f'P{i}','x':x,'y':y,'weight':1,'required':False}
                      for i,(x,y) in enumerate([(0.,0.),(2.,0.),(1.,1.732)])]}
        d['coverage'] = raw_arrays(d)[0].tolist(); validate_data(d)
        r = solve(d); lp = solve(d,relax=True)
        self.assertEqual(r['objective'],2.); self.assertAlmostEqual(lp['objective'],3.)
        self.assertEqual(enumerate_optimum(d)['objective'],2.)
        self.assertTrue(check_plan(d,lp['x'],lp['objective'],relax=True)['passed'])

    def test_greedy_admissible_base(self):
        g = greedy(self.data)
        self.assertTrue(g['feasible']); self.assertEqual(g['objective'],99.)
        self.assertTrue(check_plan(self.data,g['x'],g['objective'])['passed'])

    def test_greedy_has_no_optimality_guarantee(self):
        d = independent_cameras(); validate_data(d)
        g = greedy(d); exact = enumerate_optimum(d)
        self.assertEqual(g['objective'],5.); self.assertEqual(exact['objective'],6.)
        self.assertEqual(solve(d)['objective'],6.)
        self.assertTrue(check_plan(d,g['x'],5.)['passed'])

    def test_checker_rejects_wrong_objective_and_cover(self):
        x = self.base['x'].copy()
        self.assertFalse(check_plan(self.data,x,100.)['passed'])
        x[15+10] = 1.  # P11 is not physically observed.
        self.assertFalse(check_plan(self.data,x,103.,big_m=1e6)['passed'])

    def test_checker_rebuilds_geometry(self):
        d = copy.deepcopy(self.data); d['coverage'] = np.zeros((20,15),dtype=int).tolist()
        self.assertTrue(check_plan(d,self.base['x'],99.)['passed'])
        with self.assertRaises(ValueError):
            validate_data(d)

    def test_checker_budget_availability_and_required(self):
        for modification in ['budget','availability','required']:
            with self.subTest(modification=modification):
                d = copy.deepcopy(self.data); x = self.base['x'].copy()
                if modification == 'budget':
                    d['budget'] = 38.
                elif modification == 'availability':
                    d['candidates'][1]['available'] = False
                else:
                    x = [0.]*35
                self.assertFalse(check_plan(d,x,99. if modification != 'required' else 0.)['passed'])

    def test_malformed_vectors_rejected(self):
        self.assertFalse(check_plan(self.data,[0.],0.)['passed'])
        x = self.base['x'].copy(); x[0] = float('nan')
        self.assertFalse(check_plan(self.data,x,99.)['passed'])

    def test_scaling_reproducibility_and_feasibility(self):
        for n in [10,20,40]:
            d = generate_data(n,round(4*n/3),11203+n,scaling=True)
            self.assertEqual(d,generate_data(n,round(4*n/3),11203+n,scaling=True))
            validate_data(d); r = solve(d,time_limit=10.)
            self.assertTrue(r['optimal']); self.assertTrue(check_plan(d,r['x'],r['objective'])['passed'])
        with self.assertRaises(ValueError):
            binary_masks(40)

    def test_input_validation(self):
        for key,value in [('cost',0),('radius',-1),('available',1)]:
            d = copy.deepcopy(self.data); d['candidates'][0][key] = value
            with self.assertRaises(ValueError):
                validate_data(d)
        d = copy.deepcopy(self.data); d['candidates'][0]['id'] = d['candidates'][1]['id']
        with self.assertRaises(ValueError):
            validate_data(d)


if __name__ == '__main__':
    unittest.main()
