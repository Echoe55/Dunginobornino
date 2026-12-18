"""Start it from the project folder:  python src/<this folder>"""
import asyncio
import json
import os
import sys

import messages
from network import Recorder, listen

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))


async def serve():
    with open(os.path.join(HERE, 'settings.json'), encoding='utf-8') as f:
        settings = json.load(f)
    if not settings['tcp'] and not settings['udp']:
        sys.exit('settings.json lists no ports: put in the ones the game connects to')
    recorder = Recorder(os.path.join(ROOT, 'local', 'logs', os.path.basename(HERE), 'messages.ndjson'))
    try:
        await listen(settings, messages.receive, recorder)
    except OSError as e:
        sys.exit(f'cannot listen: {e}')
    for kind in ('tcp', 'udp'):
        for port in settings[kind]:
            print(f"LISTENING  {kind} {settings['bind']}:{port}", flush=True)
    print(f'recording to {recorder.path}', flush=True)
    print('READY', flush=True)
    await asyncio.Event().wait()


if __name__ == '__main__':
    try:
        asyncio.run(serve())
    except KeyboardInterrupt:
        pass
