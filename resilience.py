"""Analyze dependency resilience without changing deployed state."""
from collections import defaultdict, deque


def assess(resources, critical):
    by_name = {resource['name']: resource for resource in resources}
    if not isinstance(critical, str) or critical not in by_name:
        raise ValueError('Unknown critical resource')
    downstream = defaultdict(set)
    for resource in resources:
        for dependency in resource['depends']:
            downstream[dependency].add(resource['name'])
    def closure(start, edges):
        visited = set()
        queue = deque([start])
        while queue:
            current = queue.popleft()
            for neighbor in edges(current):
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(neighbor)
        return visited
    upstream = closure(critical, lambda name: by_name[name]['depends'])
    scenarios = []
    for name in sorted(upstream | {critical}):
        impacted = closure(name, lambda node: downstream[node]) | {name}
        scenarios.append({
            'failed': name,
            'affected': sorted(impacted),
            'cpu_at_risk': sum(by_name[node]['cpu'] for node in impacted),
            'ram_at_risk': sum(by_name[node]['ram'] for node in impacted),
        })
    scenarios.sort(key=lambda row: (-len(row['affected']), row['failed']))
    return {'critical': critical, 'required_dependencies': sorted(upstream),
            'scenarios': scenarios, 'mode': 'static dependency analysis'}
