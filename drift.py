"""Compare a proposed configuration with saved simulated state, without mutation."""
from compiler import compile_config


def compare(source, observed):
    desired = {r['name']: r for r in compile_config(source)}
    actual = {r['name']: r for r in observed}
    findings = []
    for name in sorted(desired.keys() | actual.keys()):
        if name not in actual:
            findings.append({'name': name, 'status': 'missing'})
        elif name not in desired:
            findings.append({'name': name, 'status': 'unexpected'})
        else:
            fields = {key: {'desired': value, 'observed': actual[name].get(key)}
                      for key, value in desired[name].items() if actual[name].get(key) != value}
            if fields:
                findings.append({'name': name, 'status': 'changed', 'fields': fields})
    return {'mode': 'simulation', 'findings': findings, 'aligned': not findings}
