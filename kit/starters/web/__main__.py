"""Start it from the project folder:  python src/<this folder>"""
import asyncio
import json
import os
import ssl
import sys

import aiohttp
from aiohttp import web

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'kit', 'tools'))

from core.app import build_app                                  # noqa: E402  (these need the path above)
from core.recorder import Recorder                              # noqa: E402
from platforms import current                                   # noqa: E402

CERTIFICATE = os.path.join(ROOT, 'local', 'certs', 'server.pem')
CERTIFICATE_KEY = os.path.join(ROOT, 'local', 'certs', 'server.key')


def tls():
    """The HTTPS settings, or None until kit/tools/make_cert.py has been run."""
    if not os.path.isfile(CERTIFICATE):
        return None
    context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    context.load_cert_chain(CERTIFICATE, CERTIFICATE_KEY)
    return context


async def answers(url):
    """Starting without an error is not the same as listening, so ask."""
    try:
        async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=False)) as s, s.get(url) as r:
            return r.status == 200
    except aiohttp.ClientError:
        return False


async def serve():
    with open(os.path.join(HERE, 'settings.json'), encoding='utf-8') as f:
        settings = json.load(f)
    recorder = Recorder(os.path.join(ROOT, 'local', 'logs', os.path.basename(HERE), 'requests.ndjson'))
    runner = web.AppRunner(build_app(recorder))
    await runner.setup()
    context = tls()
    sites = [('http', settings['http'], None)] + ([('https', settings['https'], context)] if context else [])
    try:
        for scheme, port, ssl_context in sites:
            try:
                await web.TCPSite(runner, settings['bind'], port, ssl_context=ssl_context).start()
            except OSError as e:
                sys.exit(f'cannot listen on port {port}: {e}\n{current.LOW_PORT_HELP}')
            url = f"{scheme}://{settings['bind']}:{port}"
            if not await answers(url + '/_custom/health'):
                sys.exit(f'{url} was started but does not answer')
            print(f'LISTENING  {url}')
        if not context:
            print('no certificate yet, so HTTPS is off. To turn it on: python kit/tools/make_cert.py')
        print(f'recording every request to {recorder.path}')
        print('READY', flush=True)
        await asyncio.Event().wait()
    finally:
        await runner.cleanup()


if __name__ == '__main__':
    try:
        asyncio.run(serve())
    except KeyboardInterrupt:
        pass
