"""Simulated network membership and default-deny reachability."""
from ipaddress import ip_network


def topology(resources):
    networks = {r['name']: ip_network(r['cidr']) for r in resources if r['kind']=='network' and 'cidr' in r}
    members = {name: [] for name in networks}
    for resource in resources:
        if resource['kind'] not in ('server','microvm','container'):
            continue
        for name in resource['depends']:
            if name in members:
                members[name].append(resource['name'])
    result = []
    for name, network in networks.items():
        addresses = network.hosts()
        endpoints = []
        for member in members[name]:
            address = next(addresses, None)
            if address is None:
                raise ValueError('Network address capacity exceeded')
            endpoints.append({'resource': member, 'address': str(address)})
        result.append({'network': name, 'cidr': str(network), 'endpoints': endpoints, 'ingress': 'deny', 'egress': 'deny'})
    return result
