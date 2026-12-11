import hashlib
import json

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def plan(old,new):
    before={r['name']:r for r in old}
    after={r['name']:r for r in new}
    return ([dict(action='delete',name=r['name']) for r in reversed(old) if r['name'] not in after]+[dict(action='create' if r['name'] not in before else 'update' if before[r['name']]!=r else 'unchanged',name=r['name']) for r in new])
