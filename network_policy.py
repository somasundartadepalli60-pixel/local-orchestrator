"""Offline, default-deny packet policy evaluator. Never modifies host networking."""
from ipaddress import ip_address, ip_network
from topology import topology


def evaluate(resources, source, destination, protocol, port, rules):
    if protocol not in ('tcp', 'udp') or type(port) is not int or not 1 <= port <= 65535:
        raise ValueError('Invalid protocol or port')
    if not isinstance(rules, list) or len(rules) > 128:
        raise ValueError('Expected at most 128 rules')
    memberships = {}
    for network in topology(resources):
        for endpoint in network['endpoints']:
            memberships.setdefault(endpoint['resource'], set()).add(network['network'])
    if source not in memberships or destination not in memberships:
        raise ValueError('Unknown or unconnected endpoint')
    for rule in rules:
        if not isinstance(rule, dict) or set(rule) != {'source','destination','protocol','port','action'}:
            raise ValueError('Invalid rule fields')
        if rule['source'] not in memberships or rule['destination'] not in memberships:
            raise ValueError('Rule references unknown endpoint')
        if rule['protocol'] not in ('tcp','udp') or type(rule['port']) is not int or not 1 <= rule['port'] <= 65535 or rule['action'] not in ('allow','deny'):
            raise ValueError('Invalid rule values')
    shared = sorted(memberships[source] & memberships[destination])
    if not shared:
        return {'decision':'deny','reason':'No shared network','mode':'simulation'}
    for index, rule in enumerate(rules):
        if (rule['source'],rule['destination'],rule['protocol'],rule['port']) == (source,destination,protocol,port):
            return {'decision':rule['action'],'rule':index+1,'networks':shared,'mode':'simulation'}
    return {'decision':'deny','reason':'Default deny','networks':shared,'mode':'simulation'}


def subnet_capacity(cidr, requested):
    if type(requested) is not int or not 0 <= requested <= 1000000:
        raise ValueError('Invalid endpoint count')
    network = ip_network(cidr)
    reserved = 0 if network.prefixlen >= network.max_prefixlen-1 else (2 if network.version == 4 else 1)
    usable = network.num_addresses - reserved
    return {'cidr':str(network),'version':network.version,'usable':str(usable),'requested':requested,'fits':requested <= usable,'remaining':str(max(0,usable-requested))}
