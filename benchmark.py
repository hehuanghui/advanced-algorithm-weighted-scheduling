"""Reproducible timings and Python allocation peaks; no third-party dependencies."""
import argparse
import csv
import gc
import hashlib
import json
import platform
import random
import statistics
import sys
import time
import tracemalloc
from pathlib import Path
from scheduler.core import SOLVERS, Task, solve_bruteforce, solve_dp, validate
from scheduler.io import read_tasks, write_result

ROOT = Path(__file__).resolve().parent


def write_table(path, rows):
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def timed(path, algorithm):
    begin = time.perf_counter_ns()
    tasks = read_tasks(path)
    loaded = time.perf_counter_ns()
    result = SOLVERS[algorithm](tasks)
    end = time.perf_counter_ns()
    validate(tasks, result)
    return tasks, result, (loaded-begin)/1e6, (end-loaded)/1e6


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--repeats', type=int, default=5)
    args = parser.parse_args()
    if args.repeats < 3:
        parser.error('use at least three repetitions')
    out = ROOT/'results'
    out.mkdir(exist_ok=True)
    raw, summary, checks = [], [], []
    files = [ROOT/'data/sample.tsv', ROOT/'data/greedy_counterexample.tsv']
    files += sorted((ROOT/'data').glob('*/tasks.tsv'))
    for path in files:
        name = path.parent.name if path.name == 'tasks.tsv' else path.stem
        original = read_tasks(path)
        optimum = solve_dp(original)
        for algorithm in ('dp','linear','greedy'):
            if algorithm == 'linear' and len(original) > 10000:
                continue
            timed(path,algorithm)  # One unrecorded warm-up per configuration.
            entries = []
            for repeat in range(args.repeats):
                tasks, result, read_ms, solve_ms = timed(path,algorithm)
                entry = dict(dataset=name, n=len(tasks), algorithm=algorithm, repeat=repeat+1,
                             read_ms=read_ms, solve_ms=solve_ms, total_ms=read_ms+solve_ms,
                             max_value=result.max_value, selected_count=len(result.selected))
                raw.append(entry)
                entries.append(entry)
            # Separate run: profiling overhead is never mixed into timed runs.
            gc.collect()
            tracemalloc.start()
            memory_tasks = read_tasks(path)
            memory_result = SOLVERS[algorithm](memory_tasks)
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            validate(memory_tasks,memory_result)
            write_result(out/f'{name}_{algorithm}.tsv',result)
            if algorithm != 'greedy' and result.max_value != optimum.max_value:
                raise AssertionError(f'exact algorithms disagree on {name}')
            row = {k: entries[0][k] for k in ('dataset','n','algorithm','max_value','selected_count')}
            row.update(read_ms_median=statistics.median(e['read_ms'] for e in entries),
                       solve_ms_median=statistics.median(e['solve_ms'] for e in entries),
                       total_ms_median=statistics.median(e['total_ms'] for e in entries),
                       total_ms_min=min(e['total_ms'] for e in entries),
                       total_ms_max=max(e['total_ms'] for e in entries),
                       peak_python_mib=peak/(1024**2),
                       quality_ratio=result.max_value/optimum.max_value if optimum.max_value else 1)
            summary.append(row)
            print(f'{name:24} {algorithm:7} value={result.max_value:9} total={row["total_ms_median"]:9.3f} ms',flush=True)
        checks.append(dict(dataset=name, n=len(original), sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                           dp_value=optimum.max_value, selected_count=len(optimum.selected), feasible=True,
                           exact_comparison='bruteforce' if len(original)<=20 else ('linear DP' if len(original)<=10000 else 'proof + feasible certificate only')))
        if len(original)<=20:
            assert solve_bruteforce(original).max_value == optimum.max_value
    # Prefix experiment: same stress file and prefix nested across sizes.
    stress = read_tasks(ROOT/'data/stress_100k/tasks.tsv')
    scaling = []
    for n in (1000,3000,10000,30000,100000):
        ts = stress[:n]
        for algorithm in ('dp','greedy'):
            SOLVERS[algorithm](ts)
            runs=[]
            for _ in range(args.repeats):
                begin=time.perf_counter_ns()
                result=SOLVERS[algorithm](ts)
                runs.append((time.perf_counter_ns()-begin)/1e6)
                validate(ts,result)
            scaling.append(dict(n=n,algorithm=algorithm,solve_ms_median=statistics.median(runs),
                                solve_ms_min=min(runs),solve_ms_max=max(runs)))
    # Nested intervals force the linear predecessor scan to visit all previous tasks.
    adversarial=[]
    for n in (500,1000,2000,4000):
        ts=[Task(str(i),0,i+1,i+1) for i in range(n)]
        for algorithm in ('dp','linear'):
            runs=[]
            for _ in range(3):
                begin=time.perf_counter_ns()
                result=SOLVERS[algorithm](ts)
                runs.append((time.perf_counter_ns()-begin)/1e6)
                assert result.max_value == n
            adversarial.append(dict(n=n,algorithm=algorithm,solve_ms_median=statistics.median(runs)))
    write_table(out/'benchmark_raw.tsv',raw)
    write_table(out/'benchmark_summary.tsv',summary)
    write_table(out/'scaling.tsv',scaling)
    write_table(out/'adversarial.tsv',adversarial)
    metadata=dict(seed=20261208,repeats=args.repeats,warmups=1,python=sys.version,
                  platform=platform.platform(),processor=platform.processor(),
                  timing='perf_counter_ns; read and solve timed separately; solve includes sort, predecessor, DP, reconstruction; excludes validation and writing',
                  memory='separate tracemalloc run of read+solve; Python tracked allocations, not process RSS',
                  scale_source='nested prefixes of supplied stress_100k file; solve only; cached input',
                  adversarial='nested [0,i+1) intervals; solve only; three repetitions',
                  checks=checks)
    (out/'environment.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf-8')


if __name__ == '__main__': main()
