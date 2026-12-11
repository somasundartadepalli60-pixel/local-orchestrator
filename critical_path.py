"""Estimate dependency-constrained deployment duration without executing workloads."""
from graphlib import TopologicalSorter, CycleError


def estimate(resources, durations, default=30):
    if type(default) is not int or not 1 <= default <= 86400:
        raise ValueError('Default duration must be 1–86400 seconds')
    graph = {r['name']: set(r['depends']) for r in resources}
    if not isinstance(durations, dict) or set(durations) - graph.keys():
        raise ValueError('Durations must reference known resources')
    if any(type(v) is not int or not 1 <= v <= 86400 for v in durations.values()):
        raise ValueError('Duration must be 1–86400 seconds')
    if any(deps - graph.keys() for deps in graph.values()):
        raise ValueError('Missing dependency')
    try:
        order = list(TopologicalSorter(graph).static_order())
    except CycleError as exc:
        raise ValueError('Dependency cycle') from exc
    starts, finishes, parent = {}, {}, {}
    for name in order:
        previous = max(sorted(graph[name]), key=finishes.get, default=None)
        parent[name] = previous
        starts[name] = finishes[previous] if previous else 0
        finishes[name] = starts[name] + durations.get(name, default)
    total = max(finishes.values(), default=0)
    latest = dict.fromkeys(graph, total)
    for name in reversed(order):
        for dep in graph[name]:
            latest[dep] = min(latest[dep], latest[name] - durations.get(name, default))
    path = []
    cursor = max(sorted(graph), key=finishes.get, default=None)
    while cursor is not None:
        path.append(cursor)
        cursor = parent[cursor]
    return {
        'mode': 'estimated; unlimited parallel capacity',
        'duration_seconds': total,
        'critical_path': path[::-1],
        'tasks': [dict(name=n, start=starts[n], finish=finishes[n],
                       slack=latest[n]-finishes[n]) for n in order],
    }
