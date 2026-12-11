"""Bound request buffering before FastAPI parses untrusted JSON."""
from starlette.responses import JSONResponse


class RequestLimitMiddleware:
    def __init__(self, app, maximum=262144):
        self.app = app
        self.maximum = maximum

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            await self.app(scope, receive, send)
            return
        headers = dict(scope['headers'])
        declared = headers.get(b'content-length')
        if declared is not None:
            if not declared.isdigit() or len(declared) > 20:
                await self.reject(scope, receive, send, 400)
                return
            if int(declared) > self.maximum:
                await self.reject(scope, receive, send, 413)
                return
        body = bytearray()
        while True:
            message = await receive()
            if message['type'] == 'http.disconnect':
                return
            chunk = message.get('body', b'')
            if len(body) + len(chunk) > self.maximum:
                await self.reject(scope, receive, send, 413)
                return
            body.extend(chunk)
            if not message.get('more_body', False):
                break
        delivered = False

        async def replay():
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {'type': 'http.request', 'body': bytes(body), 'more_body': False}

        await self.app(scope, replay, send)

    async def reject(self, scope, receive, send, status):
        message = 'Request too large' if status == 413 else 'Invalid content length'
        response = JSONResponse({'error': message}, status_code=status,
                                headers={'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff'})
        await response(scope, receive, send)
