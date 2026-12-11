"""Preview dependency-aware deployment with a bounded number of workers."""
from graphlib import TopologicalSorter, CycleError
from heapq import heappush, heappop
from critical_path import estimate


def preview(resources, durations, default, workers):
    if type(workers) is not int or not 1 <= workers <= 128:
        raise ValueError('Workers must be 1–128')
    baseline = estimate(resources, durations, default)
    graph = TopologicalSorter({r['name']: r['depends'] for r in resources})
    try:
        graph.prepare()
    except CycleError as exc:
        raise ValueError('Dependency cycle') from exc
    ready, running, tasks = [], [], []
    now = 0
    while graph.is_active():
        for name in graph.get_ready():
            heappush(ready, name)
        while ready and len(running) < workers:
            name = heappop(ready)
            finish = now + durations.get(name, default)
            heappush(running, (finish, name))
            tasks.append({'name': name, 'start': now, 'finish': finish})
        if not running:
            raise ValueError('Unable to schedule remaining resources')
        now = running[0][0]
        while running and running[0][0] == now:
            _, name = heappop(running)
            graph.done(name)
    busy = sum(task['finish'] - task['start'] for task in tasks)
    return {
        'mode': 'bounded worker preview; no runtime operations',
        'workers': workers,
        'duration_seconds': now,
        'unlimited_lower_bound': baseline['duration_seconds'],
        'worker_utilization': busy / (now * workers) if now else 0,
        'tasks': tasks,
    }
