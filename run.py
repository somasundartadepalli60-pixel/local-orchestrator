from execution_queue import preview as preview_queue
from critical_path import estimate
from maintenance import maintenance_plan
from resilience import assess
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from contextlib import closing
import json, sqlite3, re, getpass, ssl, argparse, time
from http.cookies import SimpleCookie
from identity import initialize, authenticate, authorized, token_digest
from audit import append, verify
from topology import topology
from analysis_engine import analyze, failure_impact, compare_networks
from workspace import initialize_workspace, save_draft, list_drafts, delete_draft, inspect_workspace
ROOT=Path(__file__).parent
DB=ROOT/'state.db'
from compiler import compile_config
from reconciliation import plan, digest
from runtime import SimulationRuntime
from router import inspect_networks
import approvals
from diagnostics import capabilities
from drift import compare
from network_policy import evaluate, subnet_capacity
from scheduling import schedule
from revision_tools import compare_revisions, export_revision
import throttling
from recovery import export_archive, import_archive, validate_archive
def state(db):
    row=db.execute('SELECT payload FROM revisions ORDER BY id DESC LIMIT 1').fetchone()
    return json.loads(row[0]) if row else []
def init():
    with closing(sqlite3.connect(DB)) as db, db:
        db.executescript("""CREATE TABLE IF NOT EXISTS revisions(id INTEGER PRIMARY KEY, payload TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS identity(id INTEGER PRIMARY KEY, salt BLOB, verifier TEXT);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, expires REAL);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, action TEXT, detail TEXT, hash TEXT);""")
        initialize_workspace(db)
        approvals.initialize(db)
        throttling.initialize(db)
class Handler(BaseHTTPRequestHandler):
    secure = False
    def token(self):
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get('Cookie',''))
            return cookie['session'].value if 'session' in cookie else ''
        except Exception:
            return ''
    def logged_in(self, db):
        return authorized(db, self.token())

    def send_data(self,data,status=200,kind='application/json',cookie=None):
        body=json.dumps(data).encode() if kind=='application/json' else data
        self.send_response(status);
        if cookie is not None: self.send_header('Set-Cookie',cookie)
        self.send_header('Content-Type',kind); self.send_header('Content-Length',str(len(body))); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Content-Security-Policy',"default-src 'self'; object-src 'none'; frame-ancestors 'none'"); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.headers.get('Host') not in ('127.0.0.1:8000','localhost:8000'): return self.send_data({'error':'Invalid host'},403)
        if self.path in ('/','/app.js','/style.css'):
            name,kind={'/':('index.html','text/html'),'/app.js':('app.js','text/javascript'),'/style.css':('style.css','text/css')}[self.path]
            return self.send_data((ROOT/'static'/name).read_bytes(),kind=kind)
        if self.path.startswith('/api/'):
            with closing(sqlite3.connect(DB)) as db, db:
                if not self.logged_in(db): return self.send_data({'error':'Login required'},401)
                if self.path=='/api/archive': return self.send_data(export_archive(db))
                if self.path=='/api/diagnostics': return self.send_data(capabilities(db))
                if self.path=='/api/drafts': return self.send_data(list_drafts(db))
                if self.path=='/api/audit':
                    rows=db.execute('SELECT action,detail,hash FROM audit ORDER BY id').fetchall()
                    return self.send_data({'valid':verify(rows),'events':rows[-100:]})
                if self.path=='/api/topology': return self.send_data(topology(state(db)))
        if self.path=='/api/state':
            with closing(sqlite3.connect(DB)) as db, db: return self.send_data({'resources':state(db),'history':db.execute('SELECT id,created FROM revisions ORDER BY id DESC').fetchall()})
        self.send_data({'error':'Not found'},404)
    def do_POST(self):
        if self.headers.get('Host') not in ('127.0.0.1:8000','localhost:8000') or self.headers.get('Origin') not in tuple(('https' if self.secure else 'http')+'://'+h for h in ('127.0.0.1:8000','localhost:8000')): return self.send_data({'error':'Invalid origin'},403)
        if self.headers.get('Content-Type')!='application/json': return self.send_data({'error':'JSON required'},415)
        try:
            n=int(self.headers.get('Content-Length',0))
            if not 0<n<=100000: raise ValueError('Invalid request size')
            data=json.loads(self.rfile.read(n))
            if not isinstance(data, dict): raise ValueError("JSON object required")
            with closing(sqlite3.connect(DB)) as db, db:
                db.execute("BEGIN IMMEDIATE")
                if self.path=='/api/login':
                    if not throttling.allowed(db): return self.send_data({'error':'Login temporarily throttled'},429)
                    token=authenticate(db,data.get('password'))
                    throttling.record(db,bool(token))
                    append(db,'login','success' if token else 'denied')
                    db.commit()
                    if not token: return self.send_data({'error':'Invalid credentials'},401)
                    return self.send_data({'ok':True},cookie='session='+token+'; Path=/; HttpOnly; SameSite=Strict'+('; Secure' if self.secure else ''))
                if not self.logged_in(db): return self.send_data({'error':'Login required'},401)
                if self.path=='/api/logout':
                    db.execute('DELETE FROM sessions WHERE token=?',(token_digest(self.token()),))
                    db.commit()
                    return self.send_data({'ok':True},cookie='session=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict')
                if not isinstance(data, dict): raise ValueError('JSON object required')
                if self.path=='/api/archive/preview': return self.send_data({'drafts':[d['name'] for d in validate_archive(data['archive'])]})
                if self.path=='/api/archive/import':
                    result=import_archive(db,data['archive'])
                    append(db,'archive import',str(result['imported']))
                    db.commit()
                    return self.send_data(result)
                if self.path=='/api/execution-queue': return self.send_data(preview_queue(compile_config(data['source']),data['durations'],data['default'],data['workers']))
                if self.path=='/api/critical-path': return self.send_data(estimate(compile_config(data['source']),data['durations'],data['default']))
                if self.path=='/api/maintenance': return self.send_data(maintenance_plan(compile_config(data['source']),data['selected']))
                if self.path=='/api/resilience': return self.send_data(assess(compile_config(data['source']),data['critical']))
                if self.path=='/api/inspect': return self.send_data(inspect_workspace(data['source']))
                if self.path in ('/api/draft/save','/api/draft/delete'):
                    result = save_draft(db,data['name'],data['source']) if self.path.endswith('/save') else delete_draft(db,data['name'])
                    append(db,self.path,data['name'])
                    db.commit()
                    return self.send_data(result)
                if self.path=='/api/schedule': return self.send_data(schedule(compile_config(data['source']),data['cpu'],data['ram']))
                if self.path=='/api/packet': return self.send_data(evaluate(compile_config(data['source']),data['from'],data['to'],data['protocol'],data['port'],data['rules']))
                if self.path=='/api/subnet': return self.send_data(subnet_capacity(data['cidr'],data['requested']))
                if self.path=='/api/revision/compare': return self.send_data(compare_revisions(db,data['first'],data['second']))
                if self.path=='/api/revision/export': return self.send_data(export_revision(db,data['revision']))
                old=state(db)
                if self.path=='/api/drift': return self.send_data(compare(data['source'],old))
                if self.path=='/api/analyze':
                    return self.send_data(analyze(compile_config(data['source']), int(data['cpu_limit']), int(data['ram_limit'])))
                if self.path=='/api/failure':
                    return self.send_data(failure_impact(compile_config(data['source']), data['failed']))
                if self.path=='/api/networks':
                    return self.send_data(compare_networks(data['first'], data['second']))
                if self.path=='/api/rollback':
                    row=db.execute('SELECT payload FROM revisions WHERE id=?',(int(data['id']),)).fetchone()
                    if not row: raise ValueError('Unknown revision')
                    new=json.loads(row[0])
                elif self.path in ('/api/plan','/api/apply','/api/analyze'): new=compile_config(data['source'])
                else: return self.send_data({'error':'Not found'},404)
                if self.path=='/api/analyze': return self.send_data(analyze(new))
                changes=plan(old,new)
                approval = None
                if self.path=='/api/plan':
                    approval = approvals.issue(db,new)
                    db.commit()
                if self.path=='/api/apply':
                    approvals.consume(db,data.get('approval'),new)
                if self.path!='/api/plan':
                    if inspect_networks(new): raise ValueError('Overlapping networks')
                    topology(new)
                    new=SimulationRuntime().apply(new)
                    append(db,self.path,digest(new))
                    db.execute('INSERT INTO revisions(payload) VALUES (?)',(json.dumps(new),))
                    db.commit()
                self.send_data({'approval':approval,'resources':new,'changes':changes,'cpu':sum(r['cpu'] for r in new),'ram':sum(r['ram'] for r in new)})
        except (ValueError,KeyError,TypeError,RecursionError) as e: self.send_data({'error':str(e)},400)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--cert')
    parser.add_argument('--key')
    args=parser.parse_args()
    init()
    with closing(sqlite3.connect(DB)) as db, db:
        if not db.execute('SELECT 1 FROM identity').fetchone():
            initialize(db,getpass.getpass('Create local administrator password: '))
    server=ThreadingHTTPServer(('127.0.0.1',8000),Handler)
    if args.cert and args.key:
        context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version=ssl.TLSVersion.TLSv1_3
        context.load_cert_chain(args.cert,args.key)
        server.socket=context.wrap_socket(server.socket,server_side=True)
        Handler.secure=True
    print('Open '+('https' if Handler.secure else 'http')+'://127.0.0.1:8000')
    server.serve_forever()
