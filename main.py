"""Run `python main.py --help`. Core solver uses the standard library only."""
import argparse
import json
import sys
from pathlib import Path
from scheduler.core import SOLVERS, solve_dp, validate
from scheduler.io import read_tasks, read_result, write_result


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description='Weighted interval scheduling / 带收益任务调度')
    subs = p.add_subparsers(dest='command', required=True)
    schedule = subs.add_parser('schedule', help='solve and write the course TSV result')
    schedule.add_argument('--tasks', required=True)
    schedule.add_argument('--out', required=True)
    schedule.add_argument('--algorithm', choices=SOLVERS, default='dp')
    verify = subs.add_parser('verify', help='verify feasibility, value and optimal objective')
    verify.add_argument('--tasks', required=True)
    verify.add_argument('--result', required=True)
    args = p.parse_args(argv)
    try:
        if args.command == 'schedule' and Path(args.tasks).resolve() == Path(args.out).resolve():
            raise ValueError('output must not overwrite input')
        tasks = read_tasks(args.tasks)
        if args.command == 'schedule':
            result = SOLVERS[args.algorithm](tasks)
            validate(tasks, result)
            write_result(args.out, result)
            print(json.dumps({'algorithm': args.algorithm, 'tasks': len(tasks),
                              'max_value': result.max_value, 'selected_count': len(result.selected),
                              'output': str(Path(args.out))}, ensure_ascii=False))
        else:
            result = read_result(args.result, tasks)
            validate(tasks, result)
            optimum = solve_dp(tasks).max_value
            if result.max_value != optimum:
                raise ValueError(f'feasible but suboptimal: {result.max_value}, optimum={optimum}')
            print(json.dumps({'feasible': True, 'optimal_by_dp': True, 'max_value': optimum}))
        return 0
    except (ValueError, OSError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
