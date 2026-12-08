import csv
from pathlib import Path
from .core import Task, Solution


def read_tasks(path: str | Path) -> list[Task]:
    tasks, ids = [], set()
    with open(path, encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, delimiter='\t')
        if reader.fieldnames != ['task_id', 'start', 'end', 'value']:
            raise ValueError('expected TSV header: task_id, start, end, value')
        for line, row in enumerate(reader, 2):
            try:
                task_id = row['task_id']
                if None in row or not task_id or any(c in task_id for c in ',\t\r\n'):
                    raise ValueError('invalid ID or extra columns')
                t = Task(task_id, int(row['start']), int(row['end']), int(row['value']))
                if t.start >= t.end or t.value <= 0:
                    raise ValueError('require start < end and value > 0')
                if task_id in ids:
                    raise ValueError('duplicate ID')
            except (ValueError, TypeError, KeyError) as exc:
                raise ValueError(f'line {line}: {exc}') from exc
            ids.add(task_id)
            tasks.append(t)
    return tasks


def write_result(path: str | Path, result: Solution) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f, delimiter='\t', lineterminator='\n')
        writer.writerow(['max_value', 'selected_count', 'selected_ids'])
        writer.writerow([result.max_value, len(result.selected), ','.join(t.task_id for t in result.selected)])


def read_result(path: str | Path, tasks: list[Task]) -> Solution:
    with open(path, encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, delimiter='\t')
        if reader.fieldnames != ['max_value', 'selected_count', 'selected_ids']:
            raise ValueError('invalid result header')
        rows = list(reader)
    if len(rows) != 1 or None in rows[0] or any(value is None for value in rows[0].values()):
        raise ValueError('result must contain exactly one data row')
    row = rows[0]
    ids = row['selected_ids'].split(',') if row['selected_ids'] else []
    if len(ids) != int(row['selected_count']):
        raise ValueError('selected_count does not match IDs')
    by_id = {t.task_id: t for t in tasks}
    try:
        return Solution(int(row['max_value']), [by_id[i] for i in ids])
    except KeyError as exc:
        raise ValueError(f'unknown selected ID: {exc}') from exc
