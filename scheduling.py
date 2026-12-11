"""Deterministic capacity planning, without launching workloads."""
from graphlib import TopologicalSorter


def schedule(resources, cpu, ram):
    if any(type(v) is not int or not 1 <= v <= 1000000 for v in (cpu,ram)):
        raise ValueError('Invalid host capacity')
    by_name = {r['name']:r for r in resources}
    graph = TopologicalSorter({r['name']:r['depends'] for r in resources})
    graph.prepare()
    waves = []
    rejected = {}
    remaining_cpu, remaining_ram = cpu, ram
    while graph.is_active():
        ready = sorted(graph.get_ready())
        accepted = []
        for name in ready:
            resource = by_name[name]
            if any(dep in rejected for dep in resource['depends']):
                rejected[name] = 'Dependency rejected'
            elif resource['cpu'] > remaining_cpu or resource['ram'] > remaining_ram:
                rejected[name] = 'Insufficient remaining capacity'
            else:
                remaining_cpu -= resource['cpu']
                remaining_ram -= resource['ram']
                accepted.append(name)
            graph.done(name)
        if accepted:
            waves.append(accepted)
    return {'waves':waves,'rejected':rejected,'remaining_cpu':remaining_cpu,'remaining_ram':remaining_ram,'admitted':not rejected,'mode':'planning'}
