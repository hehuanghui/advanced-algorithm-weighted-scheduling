"""Algorithms implemented directly for the algorithm design course."""
from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class Task:
    task_id: str
    start: int
    end: int
    value: int


@dataclass
class Solution:
    max_value: int
    selected: list[Task]


def ordered(tasks: Iterable[Task]) -> list[Task]:
    return sorted(tasks, key=lambda t: (t.end, t.start, t.task_id))


def predecessor(ends: list[int], start: int, stop: int) -> int:
    """Rightmost end <= start in ends[:stop], or -1; hand-written binary search."""
    lo, hi = 0, stop
    while lo < hi:
        mid = (lo + hi) // 2
        if ends[mid] <= start:
            lo = mid + 1
        else:
            hi = mid
    return lo - 1


def solve_dp(tasks: Iterable[Task], *, linear: bool = False) -> Solution:
    ts = ordered(tasks)
    n = len(ts)
    ends = [t.end for t in ts]
    dp = [0] * (n + 1)
    pred = [-1] * n
    take = [False] * n
    for i, t in enumerate(ts):
        if linear:
            j = i - 1
            while j >= 0 and ts[j].end > t.start:
                j -= 1
        else:
            j = predecessor(ends, t.start, i)
        pred[i] = j
        include = t.value + dp[j + 1]
        # Equal values deterministically prefer skipping the current task.
        if include > dp[i]:
            dp[i + 1] = include
            take[i] = True
        else:
            dp[i + 1] = dp[i]
    chosen = []
    i = n - 1
    while i >= 0:
        if take[i]:
            chosen.append(ts[i])
            i = pred[i]
        else:
            i -= 1
    chosen.reverse()
    return Solution(dp[n], chosen)


def solve_greedy(tasks: Iterable[Task]) -> Solution:
    selected = []
    for t in ordered(tasks):
        if not selected or selected[-1].end <= t.start:
            selected.append(t)
    return Solution(sum(t.value for t in selected), selected)


def solve_bruteforce(tasks: Iterable[Task]) -> Solution:
    """Independent subset oracle, O(n*2**n), restricted to n <= 20."""
    ts = sorted(tasks, key=lambda t: (t.start, t.end, t.task_id))
    if len(ts) > 20:
        raise ValueError('bruteforce is restricted to at most 20 tasks')
    best = Solution(0, [])
    for mask in range(1 << len(ts)):
        picked = []
        value = 0
        for i, t in enumerate(ts):
            if mask & (1 << i):
                if picked and picked[-1].end > t.start:
                    break
                picked.append(t)
                value += t.value
        else:
            if value > best.max_value:
                best = Solution(value, picked)
    return best


SOLVERS = {'dp': solve_dp, 'linear': lambda ts: solve_dp(ts, linear=True),
           'greedy': solve_greedy, 'bruteforce': solve_bruteforce}


def validate(tasks: list[Task], result: Solution) -> None:
    """Checks the certificate's feasibility and value, not optimality."""
    by_id = {t.task_id: t for t in tasks}
    ids = [t.task_id for t in result.selected]
    if len(ids) != len(set(ids)):
        raise ValueError('repeated task in result')
    if any(by_id.get(t.task_id) != t for t in result.selected):
        raise ValueError('result contains unknown or altered task')
    ts = sorted(result.selected, key=lambda t: (t.start, t.end))
    if any(a.end > b.start for a, b in zip(ts, ts[1:])):
        raise ValueError('selected tasks overlap')
    if sum(t.value for t in ts) != result.max_value:
        raise ValueError('reported value does not match selected tasks')
