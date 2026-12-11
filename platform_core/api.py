"""Local-only FastAPI entry point for account and workspace operations."""
from pathlib import Path
from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field, StrictBool
from .store import Store
from .health import readiness
from .request_limits import RequestLimitMiddleware
from . import workspace_history
from . import security, projects, account_sessions, password_change, templates, events, account_directory, account_status, admin_roles, ownership, recovery_codes, recovery_limits, recovery_inventory


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class LoginCredentials(Credentials):
    otp: str | None = Field(default=None, min_length=6, max_length=6)


class AuthenticatorConfirm(BaseModel):
    otp: str = Field(min_length=6, max_length=6)


class AuthenticatorDisable(AuthenticatorConfirm):
    password: str = Field(min_length=1, max_length=128)


class RecoveryIssue(BaseModel):
    password: str = Field(min_length=1, max_length=128)


class RecoveryReset(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    code: str = Field(min_length=40, max_length=40)
    new_password: str = Field(min_length=12, max_length=128)


class AccountStatus(BaseModel):
    enabled: StrictBool


class AdministratorRole(BaseModel):
    administrator: StrictBool


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)


class WorkspaceInput(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    environment: str


class WorkspaceUpdate(WorkspaceInput):
    revision: int = Field(ge=1)


class WorkspaceDelete(BaseModel):
    revision: int = Field(ge=1)
    confirmation: str = Field(min_length=1, max_length=80)


class OwnershipTransfer(WorkspaceDelete):
    recipient: int = Field(ge=1)


class TemplateImport(BaseModel):
    template: dict
    name: str | None = Field(default=None, min_length=1, max_length=80)


class MembershipInput(BaseModel):
    account_id: int = Field(ge=1)
    role: str


def create_app(path: Path, origin='http://127.0.0.1:8000', *, vault=None, key_directory=None):
    store = Store(path)
    store.initialize()
    if key_directory is not None:
        if vault is not None:
            raise ValueError('Specify either a vault or a key directory')
        from .startup_vault import open_vault
        vault = open_vault(store, key_directory)
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    host = origin.split('://', 1)[1]

    @app.middleware('http')
    async def local_boundary(request: Request, call_next):
        if request.headers.get('host') != host:
            return JSONResponse({'error': 'Invalid host'}, status_code=403)
        if request.method not in ('GET', 'HEAD', 'OPTIONS'):
            if request.headers.get('origin') != origin:
                return JSONResponse({'error': 'Invalid origin'}, status_code=403)
        response = await call_next(request)
        response.headers['Cache-Control'] = 'no-store'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Content-Security-Policy'] = "default-src 'self'; frame-ancestors 'none'; object-src 'none'"
        return response

    for error, status in ((security.Denied, 403), (security.Invalid, 422), (security.Conflict, 409)):
        def handler(request, exc, status=status):
            return JSONResponse({'error': str(exc)}, status_code=status)
        app.add_exception_handler(error, handler)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        # Pydantic errors may contain submitted passwords or entire request bodies.
        issues = [{'location': list(error['loc']), 'type': error['type']}
                  for error in exc.errors()]
        return JSONResponse({'error': 'Invalid request', 'issues': issues}, status_code=422)

    @app.get("/api/health")
    def health():
        result = readiness(store)
        return JSONResponse(result, status_code=200 if result["status"] == "ready" else 503)

    def actor(db, request):
        return security.principal(db, request.cookies.get('platform_session'))

    @app.post('/api/accounts', status_code=201)
    def register(body: Credentials, request: Request):
        with store.transaction() as db:
            current = actor(db, request)
            if not current['administrator']:
                raise security.Denied('Administrator required')
            key = security.register(db, body.username, body.password)
            events.record(db, key, 'account.created')
            return {'id': key}

    @app.get('/api/accounts')
    def directory(request: Request, after: int = 0, limit: int = 50, prefix: str = ''):
        with store.transaction() as db:
            return account_directory.listing(db, actor(db, request), after, limit, prefix)

    @app.put('/api/accounts/{account_id}/status')
    def change_account_status(account_id: int, body: AccountStatus, request: Request):
        with store.transaction() as db:
            return account_status.set_enabled(db, actor(db, request), account_id, body.enabled)

    @app.put('/api/accounts/{account_id}/administrator')
    def change_administrator(account_id: int, body: AdministratorRole, request: Request):
        with store.transaction() as db:
            return admin_roles.set_administrator(db, actor(db, request), account_id, body.administrator)

    @app.post('/api/login')
    def login(body: LoginCredentials, response: Response):
        with store.transaction() as db:
            token = security.login(db, body.username, body.password, otp=body.otp, vault=vault)
            if token:
                events.record(db, security.principal(db, token)['id'], 'session.login')
        if not token:
            raise HTTPException(401, 'Invalid credentials or temporarily locked')
        response.set_cookie('platform_session', token, httponly=True, samesite='strict',
                            secure=origin.startswith('https:'), max_age=3600)
        return {'authenticated': True}

    @app.post('/api/logout')
    def logout(request: Request, response: Response):
        with store.transaction() as db:
            current = actor(db, request)
            events.record(db, current['id'], 'session.logout')
            security.revoke(db, request.cookies['platform_session'])
        response.delete_cookie('platform_session')
        return {'authenticated': False}

    @app.get('/api/me')
    def me(request: Request):
        with store.transaction() as db:
            return actor(db, request)

    @app.get('/api/me/authenticator')
    def authenticator_status(request: Request):
        with store.transaction() as db:
            current = actor(db, request)
            row = db.execute('SELECT confirmed,expires FROM account_totp WHERE account_id=?', (current['id'],)).fetchone()
            return {'available': vault is not None, 'enabled': bool(row and row['confirmed'])}

    @app.post('/api/me/authenticator/enroll')
    def authenticator_enroll(body: RecoveryIssue, request: Request):
        from .totp_enrollment import begin
        from .enrollment_limits import consume
        from argon2.exceptions import VerificationError
        with store.transaction() as db:
            current = actor(db, request)
            if vault is None:
                raise HTTPException(503, 'Authenticator unavailable')
            retry = consume(db, current['id'])
            if retry:
                return JSONResponse({'error': 'Enrollment rate limit exceeded'}, status_code=429, headers={'Retry-After': str(retry)})
            verifier = db.execute('SELECT verifier FROM accounts WHERE id=?', (current['id'],)).fetchone()[0]
            try:
                security.HASHER.verify(verifier, body.password)
            except VerificationError:
                return JSONResponse({'error': 'Invalid credentials'}, status_code=403)
            secret = begin(db, vault, current['id'])
            return {'secret': secret, 'expires_in': 300}

    @app.post('/api/me/authenticator/confirm')
    def authenticator_confirm(body: AuthenticatorConfirm, request: Request):
        from .totp_enrollment import confirm
        with store.transaction() as db:
            current = actor(db, request)
            if vault is None:
                raise HTTPException(503, 'Authenticator unavailable')
            if not confirm(db, vault, current['id'], body.otp):
                # Invalidate pending enrollment after a failed attempt.
                db.execute('DELETE FROM account_totp WHERE account_id=? AND confirmed=0', (current['id'],))
                return JSONResponse({'error': 'Enrollment invalid or expired'}, status_code=403)
            db.execute('DELETE FROM account_sessions WHERE account_id=? AND digest<>?', (current['id'], security.digest(request.cookies['platform_session'])))
            return {'enabled': True}

    @app.post('/api/me/authenticator/disable')
    def authenticator_disable(body: AuthenticatorDisable, request: Request, response: Response):
        with store.transaction() as db:
            current = actor(db, request)
            if vault is None:
                raise HTTPException(503, 'Authenticator unavailable')
            account = db.execute('SELECT * FROM accounts WHERE id=?', (current['id'],)).fetchone()
            # Reuse login throttling and OTP verification, then revoke every session.
            token = security.login(db, account['username'], body.password, otp=body.otp, vault=vault)
            if not token:
                return JSONResponse({'error': 'Invalid credentials or temporarily locked'}, status_code=403)
            if not db.execute('DELETE FROM account_totp WHERE account_id=? AND confirmed=1', (current['id'],)).rowcount:
                raise security.Conflict('Authenticator not enabled')
            db.execute('DELETE FROM account_sessions WHERE account_id=?', (current['id'],))
            events.record(db, current['id'], 'authenticator.disabled')
        response.delete_cookie('platform_session')
        return {'enabled': False, 'authenticated': False}

    @app.get('/api/projects/{key}/permissions')
    def project_permissions(key: int, request: Request):
        with store.transaction() as db:
            return projects.effective_permissions(db, actor(db, request), key)

    @app.get('/api/projects')
    def listing(request: Request):
        with store.transaction() as db:
            return projects.listing(db, actor(db, request))

    @app.post('/api/projects', status_code=201)
    def create(body: WorkspaceInput, request: Request):
        with store.transaction() as db:
            return projects.create(db, actor(db, request), body.name, body.environment)

    @app.put('/api/projects/{key}')
    def update(key: int, body: WorkspaceUpdate, request: Request):
        with store.transaction() as db:
            return projects.update(db, actor(db, request), key, body.name, body.environment, body.revision)

    @app.put('/api/projects/{key}/members')
    def grant(key: int, body: MembershipInput, request: Request):
        with store.transaction() as db:
            projects.grant(db, actor(db, request), key, body.account_id, body.role)
        return {'updated': True}

    @app.get('/api/sessions')
    def sessions(request: Request):
        with store.transaction() as db:
            current = actor(db, request)
            return account_sessions.inventory(db, current['id'], request.cookies['platform_session'])

    @app.delete('/api/sessions/{session_id}')
    def revoke_session(session_id: str, request: Request):
        with store.transaction() as db:
            current = actor(db, request)
            if not account_sessions.revoke_other(db, current['id'], request.cookies['platform_session'], session_id):
                raise HTTPException(404, 'Session not found')
        return {'revoked': True}

    @app.delete('/api/sessions')
    def revoke_other_sessions(request: Request):
        with store.transaction() as db:
            current = actor(db, request)
            return {'revoked': account_sessions.revoke_all_others(db, current['id'], request.cookies['platform_session'])}

    @app.get('/api/account/recovery-codes')
    def recovery_status(request: Request):
        with store.transaction() as db:
            return recovery_inventory.inventory(db, actor(db, request)['id'])

    @app.post('/api/account/recovery-codes/revoke')
    def revoke_recovery(body: RecoveryIssue, request: Request):
        with store.transaction() as db:
            current = actor(db, request)
            count = recovery_inventory.revoke(db, current['id'], body.password)
            events.record(db, current['id'], 'recovery.revoked', {'count': count})
        return {'revoked': count}

    @app.post('/api/account/recovery-codes')
    def issue_recovery(body: RecoveryIssue, request: Request):
        with store.transaction() as db:
            current = actor(db, request)
            codes = recovery_codes.issue(db, current['id'], body.password)
            events.record(db, current['id'], 'recovery.issued')
        return {'codes': codes}

    @app.post('/api/recovery/reset')
    def reset_recovery(body: RecoveryReset, response: Response):
        with store.transaction() as db:
            if not recovery_limits.allowed(db, body.username):
                return JSONResponse({'error': 'Recovery temporarily unavailable'}, status_code=429)
            try:
                key = recovery_codes.reset(db, body.username, body.code, body.new_password)
            except security.Denied:
                recovery_limits.failure(db, body.username)
                return JSONResponse({'error': 'Invalid recovery credentials'}, status_code=403)
            recovery_limits.clear(db, body.username)
            events.record(db, key, 'recovery.used')
        response.delete_cookie('platform_session')
        return {'changed': True}

    @app.post('/api/account/password')
    def change_password(body: PasswordChange, request: Request):
        with store.transaction() as db:
            current = actor(db, request)
            revoked = password_change.rotate(db, current['id'], request.cookies['platform_session'],
                                             body.current_password, body.new_password)
            events.record(db, current['id'], 'password.changed', {'revoked_sessions': revoked})
        return {'changed': True, 'revoked_sessions': revoked}

    @app.get('/api/projects/{key}/members')
    def list_members(key: int, request: Request):
        with store.transaction() as db:
            return projects.members(db, actor(db, request), key)

    @app.delete('/api/projects/{key}/members/{account_id}')
    def remove_member(key: int, account_id: int, request: Request):
        with store.transaction() as db:
            if not projects.remove_member(db, actor(db, request), key, account_id):
                raise HTTPException(404, 'Membership not found')
        return {'removed': True}

    @app.get('/api/projects/{key}/template')
    def export_template(key: int, request: Request):
        with store.transaction() as db:
            return templates.export_template(db, actor(db, request), key)

    @app.post('/api/project-templates/import', status_code=201)
    def import_template(body: TemplateImport, request: Request):
        with store.transaction() as db:
            return templates.import_template(db, actor(db, request), body.template, body.name)

    @app.get('/api/projects/{key}/activity')
    def workspace_activity(key: int, request: Request, before: int | None = None, limit: int = 50, kind: str | None = None):
        with store.transaction() as db:
            return workspace_history.history(db, actor(db, request), key, before, limit, kind)

    @app.get('/api/account/activity')
    def activity(request: Request, before: int | None = None, limit: int = 50):
        with store.transaction() as db:
            return events.history(db, actor(db, request)['id'], before, limit)

    @app.post('/api/projects/{key}/delete')
    def delete_project(key: int, body: WorkspaceDelete, request: Request):
        with store.transaction() as db:
            current = actor(db, request)
            projects.delete(db, current, key, body.revision, body.confirmation)
        return {'deleted': True}

    @app.post('/api/projects/{key}/transfer')
    def transfer_project(key: int, body: OwnershipTransfer, request: Request):
        with store.transaction() as db:
            return ownership.transfer(db, actor(db, request), key, body.recipient,
                                      body.revision, body.confirmation)

    app.add_middleware(RequestLimitMiddleware)
    return app
