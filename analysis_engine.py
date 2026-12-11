"""Offline infrastructure analysis. All prices and capacities are hypothetical."""
from collections import Counter, defaultdict
from ipaddress import ip_network


def analyze(resources, cpu_limit=32, ram_limit=128):
    if cpu_limit <= 0 or ram_limit <= 0:
        raise ValueError('Capacity must be positive')
    counts = Counter(r['kind'] for r in resources)
    cpu = sum(r['cpu'] for r in resources)
    ram = sum(r['ram'] for r in resources)
    children = defaultdict(list)
    depth = {}
    findings = []
    for r in resources:
        name = r['name']
        depth[name] = 1 + max((depth[d] for d in r['depends']), default=0)
        for dependency in r['depends']:
            children[dependency].append(name)
        if r['kind'] in ('server', 'container'):
            if not r['cpu'] or not r['ram']:
                findings.append({'resource': name, 'message': 'Compute resource has zero CPU or RAM'})
            if not r['depends']:
                findings.append({'resource': name, 'message': 'No explicit dependency declared'})
    for name, dependents in children.items():
        if len(dependents) >= 3:
            findings.append({'resource': name, 'message': 'Shared dependency: review failure impact'})
    for label, used, limit in [('CPU', cpu, cpu_limit), ('RAM', ram, ram_limit)]:
        if used > limit:
            findings.append({'resource': 'workspace', 'message': f'{label} exceeds configured capacity'})
    return {'counts': dict(counts), 'cpu': cpu, 'ram': ram,
            'cpu_percent': round(cpu / cpu_limit * 100, 2),
            'ram_percent': round(ram / ram_limit * 100, 2),
            'depth': depth, 'findings': findings,
            'estimated_monthly_units': round(cpu * 8 + ram * 2 + counts['storage'] * 5, 2)}


def failure_impact(resources, failed):
    names = {r['name'] for r in resources}
    if failed not in names:
        raise ValueError('Unknown resource')
    affected = {failed}
    for r in resources:
        if affected.intersection(r['depends']):
            affected.add(r['name'])
    return {'failed': failed, 'affected': sorted(affected), 'healthy': sorted(names - affected)}


def compare_networks(first, second):
    a, b = ip_network(first), ip_network(second)
    return {'first': str(a), 'second': str(b), 'overlap': a.overlaps(b),
            'first_addresses': a.num_addresses, 'second_addresses': b.num_addresses}
