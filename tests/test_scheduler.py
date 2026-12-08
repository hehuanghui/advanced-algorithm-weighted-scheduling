import csv
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from scheduler.core import Task, Solution, predecessor, solve_dp, solve_bruteforce, solve_greedy, validate
from scheduler.io import read_tasks, write_result, read_result

ROOT = Path(__file__).resolve().parents[1]


class AlgorithmTests(unittest.TestCase):
    def test_course_sample_and_roundtrip(self):
        tasks = read_tasks(ROOT / 'data/sample.tsv')
        result = solve_dp(tasks)
        self.assertEqual((result.max_value, [t.task_id for t in result.selected]), (11, ['T1','T2','T4']))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'result.tsv'
            write_result(path, result)
            self.assertEqual(read_result(path, tasks), result)

    def test_counterexample(self):
        tasks = read_tasks(ROOT / 'data/greedy_counterexample.tsv')
        self.assertEqual(solve_greedy(tasks).max_value, 3)
        self.assertEqual(solve_dp(tasks).max_value, 11)

    def test_boundary_cases(self):
        cases = [([], 0), ([Task('a', -2, -1, 7)], 7),
                 ([Task('a', 0, 2, 3), Task('b', 2, 3, 4)], 7),
                 ([Task('a', 0, 9, 5), Task('b', 1, 8, 9)], 9),
                 ([Task('a', 0, 1, 2), Task('b', 0, 1, 2)], 2),
                 ([Task('a', 0, 1, 10**30), Task('b', 1, 2, 10**30)], 2*10**30)]
        for tasks, expected in cases:
            with self.subTest(tasks=tasks):
                result = solve_dp(tasks)
                validate(tasks, result)
                self.assertEqual(result.max_value, expected)

    def test_independent_subset_oracle_200_cases(self):
        rng = random.Random(20261208)
        for case in range(200):
            tasks = []
            for i in range(rng.randrange(13)):
                start = rng.randrange(-5, 15)
                tasks.append(Task(str(i), start, start+rng.randrange(1, 9), rng.randrange(1, 40)))
            rng.shuffle(tasks)
            expected = solve_bruteforce(tasks).max_value
            for linear in (False, True):
                result = solve_dp(tasks, linear=linear)
                validate(tasks, result)
                self.assertEqual(result.max_value, expected, f'case {case}')

    def test_binary_search_boundary(self):
        self.assertEqual(predecessor([2,2,4,6], 2, 4), 1)
        self.assertEqual(predecessor([2,2,4,6], 0, 4), -1)
        self.assertEqual(predecessor([2,2,4,6], 100, 2), 1)
        self.assertEqual(predecessor([], 5, 0), -1)

    def test_rejects_bad_certificates(self):
        tasks = [Task('a',0,3,4),Task('b',1,4,5)]
        for result in [Solution(9,tasks), Solution(8,[tasks[0]]), Solution(8,[tasks[0],tasks[0]]),
                       Solution(4,[Task('fake',0,3,4)])]:
            with self.assertRaises(ValueError):
                validate(tasks,result)

    def test_invalid_input(self):
        for body in ['a\t0\t0\t1', 'a\t0\t1\t0', 'a\t0\t1\t1\na\t2\t3\t2',
                     'a,b\t0\t1\t1','a\t0\t1','a\t0\t1\t2\textra','a\tx\t2\t3']:
            with self.subTest(body=body), tempfile.TemporaryDirectory() as d:
                path = Path(d)/'bad.tsv'
                path.write_text('task_id\tstart\tend\tvalue\n'+body+'\n',encoding='utf-8')
                with self.assertRaises(ValueError): read_tasks(path)

    def test_cli_and_suboptimal_rejection(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/'result.tsv'
            data = ROOT/'data/greedy_counterexample.tsv'
            base = [sys.executable, str(ROOT/'main.py')]
            run = subprocess.run(base+['schedule','--tasks',str(data),'--out',str(out)],capture_output=True)
            self.assertEqual(run.returncode,0,run.stderr)
            run = subprocess.run(base+['verify','--tasks',str(data),'--result',str(out)],capture_output=True)
            self.assertEqual(run.returncode,0,run.stderr)
            write_result(out,solve_greedy(read_tasks(data)))
            run = subprocess.run(base+['verify','--tasks',str(data),'--result',str(out)],capture_output=True)
            self.assertEqual(run.returncode,2)
            out.write_text('max_value\tselected_count\tselected_ids\n11\n',encoding='utf-8')
            run = subprocess.run(base+['verify','--tasks',str(data),'--result',str(out)],capture_output=True)
            self.assertEqual(run.returncode,2)
            self.assertNotIn(b'Traceback',run.stderr)

    def test_all_official_data_feasible_and_medium_matches_linear(self):
        for path in sorted((ROOT/'data').glob('*/tasks.tsv')):
            tasks=read_tasks(path)
            result=solve_dp(tasks)
            validate(tasks,result)
            if len(tasks)<=1000:
                self.assertEqual(result.max_value,solve_dp(tasks,linear=True).max_value)


if __name__ == '__main__': unittest.main()
