import re
from graphlib import TopologicalSorter, CycleError
from ipaddress import ip_network

KINDS = {'server','microvm','container','network','storage'}
NAME = re.compile(r'[a-zA-Z][a-zA-Z0-9_-]{0,63}')

def compile_config(source):
    if not isinstance(source,str) or len(source)>65536:
        raise ValueError('Invalid source size')
    if "{" in source:
        from language import translate
        source = translate(source)
    resources = {}
    for number,line in enumerate(source.splitlines(),1):
        parts = line.split('#',1)[0].split()
        if not parts: continue
        if len(parts)<2 or parts[0] not in KINDS or not NAME.fullmatch(parts[1]):
            raise ValueError(f'Invalid declaration on line {number}')
        kind,name = parts[:2]
        if name in resources or len(resources)>=256:
            raise ValueError('Duplicate resource or resource limit exceeded')
        resource = dict(kind=kind,name=name,cpu=0,ram=0,depends=[])
        seen=set()
        for token in parts[2:]:
            key,sep,value=token.partition('=')
            if not sep or key in seen or key not in {'cpu','ram','depends','cidr'}:
                raise ValueError(f'Invalid property on line {number}')
            seen.add(key)
            if key=='depends':
                deps=value.split(',')
                if len(set(deps))!=len(deps) or not all(NAME.fullmatch(d) for d in deps): raise ValueError('Invalid dependencies')
                resource[key]=deps
            elif key=='cidr':
                if kind!='network': raise ValueError('CIDR requires network')
                resource[key]=str(ip_network(value))
            else:
                if not value.isascii() or not value.isdecimal() or len(value)>6: raise ValueError('Invalid quantity')
                quantity=int(value)
                if quantity>65536: raise ValueError('Quantity exceeds limit')
                resource[key]=quantity
        resources[name]=resource
    graph={name:r['depends'] for name,r in resources.items()}
    if any(d not in resources for deps in graph.values() for d in deps): raise ValueError('Unknown dependency')
    try: order=list(TopologicalSorter(graph).static_order())
    except CycleError as exc: raise ValueError('Dependency cycle') from exc
    return [resources[n] for n in order]
