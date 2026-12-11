"""Read-only maintenance sequencing for simulated infrastructure."""
from collections import defaultdict


def maintenance_plan(resources, selected):
    index = {r['name']: r for r in resources}
    if not isinstance(selected, list) or not selected or any(
        not isinstance(name, str) or name not in index for name in selected
    ):
        raise ValueError('Select known resource names')
    dependents = defaultdict(set)
    for name, resource in index.items():
        for dependency in resource['depends']:
            if dependency not in index:
                raise ValueError('Missing dependency: ' + dependency)
            dependents[dependency].add(name)
    affected = set(selected)
    pending = list(affected)
    while pending:
        for name in dependents[pending.pop()]:
            if name not in affected:
                affected.add(name)
                pending.append(name)
    remaining = set(affected)
    shutdown = []
    while remaining:
        wave = sorted(name for name in remaining if not dependents[name] & remaining)
        if not wave:
            raise ValueError('Dependency cycle prevents maintenance')
        shutdown.append(wave)
        remaining.difference_update(wave)
    return {
        'mode': 'preview only; no runtime operations',
        'requested': sorted(set(selected)),
        'affected': sorted(affected),
        'additional_affected': sorted(affected - set(selected)),
        'shutdown_waves': shutdown,
        'startup_waves': list(reversed(shutdown)),
        'cpu_unavailable': sum(index[n]['cpu'] for n in affected),
        'ram_unavailable': sum(index[n]['ram'] for n in affected),
    }
