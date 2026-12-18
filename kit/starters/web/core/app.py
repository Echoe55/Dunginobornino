"""Puts the server together: the recorder, every feature in features/, and a catch-all for what is not implemented yet."""
import importlib
import pkgutil

from aiohttp import web

import features
from core import sockets
from core.recorder import RECORDER

MAX_BODY_BYTES = 64 << 20


def feature_modules():
    """Every module in features/. A name starting with _ is an example and is not loaded."""
    names = sorted(m.name for m in pkgutil.iter_modules(features.__path__) if not m.name.startswith('_'))
    return [importlib.import_module(f'features.{n}') for n in names]


async def unhandled(request):
    """The client asked for something we do not have. Say so plainly: an invented success would hide the gap."""
    if request.headers.get('Upgrade', '').lower() == 'websocket':
        return await sockets.listen(request)
    return web.json_response({'error': 'not implemented by this server'}, status=404)


async def health(_request):
    return web.json_response({'ok': True})


async def unhandled_report(request):
    """What the client asks for and does not get, most asked first. A very high count is a client stuck retrying."""
    return web.json_response([{'request': k, 'count': n} for k, n in request.app[RECORDER].unhandled.most_common()])


def build_app(recorder):
    app = web.Application(middlewares=[recorder.middleware], client_max_size=MAX_BODY_BYTES)
    app[RECORDER] = recorder
    app.router.add_get('/_custom/health', health)
    app.router.add_get('/_custom/unhandled', unhandled_report)
    for module in feature_modules():
        app.add_routes(module.routes)
    app.router.add_route('*', '/{path:.*}', unhandled)          # last, so anything above wins
    recorder.catch_all = unhandled
    return app
