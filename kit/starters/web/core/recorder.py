"""Writes down everything the client sends and everything we answer, one JSON object per line.

What a client sends is the best documentation there is of what it expects: field names, spelling, value formats, how often it asks.
The log can hold login tokens. It goes in local/, which is never committed.
"""
import base64
import collections
import json
import os
import time

from aiohttp import web


def as_text(data):
    """Text as it is; anything else as base64, marked."""
    try:
        return data.decode('utf-8')
    except UnicodeDecodeError:
        return 'base64:' + base64.b64encode(data).decode()


class Recorder:
    def __init__(self, path):
        self.path = path
        self.unhandled = collections.Counter()
        self.catch_all = None           # the handler that means "nothing implements this"; set by build_app
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.file = open(path, 'a', encoding='utf-8', newline='\n')

        @web.middleware
        async def middleware(request, handler):
            return await self._record(request, handler)
        self.middleware = middleware

    def write(self, kind, **fields):
        self.file.write(json.dumps({'time': time.time(), 'kind': kind, **fields}) + '\n')
        self.file.flush()

    async def _record(self, request, handler):
        if request.path.startswith('/_custom/'):
            return await handler(request)
        handled = request.match_info.handler is not self.catch_all
        fields = {'method': request.method, 'host': request.host, 'path': request.path, 'query': request.query_string,
                  'headers': dict(request.headers), 'body': as_text(await request.read()), 'handled': handled}
        if not handled:
            key = f'{request.method} {request.path}'
            self.unhandled[key] += 1
            if self.unhandled[key] == 1:
                print(f'NOT IMPLEMENTED  {key}', flush=True)
        try:
            response = await handler(request)
        except web.HTTPException as e:
            self.write('http', **fields, status=e.status)
            raise
        except Exception as e:
            self.write('http', **fields, status=500, error=repr(e))
            raise
        body = getattr(response, 'body', None)
        self.write('http', **fields, status=response.status, answer=as_text(body) if isinstance(body, bytes) else None)
        return response

    def frame(self, path, direction, data):
        self.write('socket', path=path, direction=direction, data=as_text(data) if isinstance(data, bytes) else data)


RECORDER = web.AppKey('recorder', Recorder)
