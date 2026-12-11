from ipaddress import ip_network

def inspect_networks(resources):
    networks=[(r['name'],ip_network(r['cidr'])) for r in resources if 'cidr' in r]
    return [{'first':a,'second':b} for i,(a,x) in enumerate(networks) for b,y in networks[i+1:] if x.version==y.version and x.overlaps(y)]
