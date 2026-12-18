"""WebSockets, with every frame recorded in both directions.

Read the upgrade request's headers in the log before guessing at a message format: a client often states its protocol there (a
subprotocol, or markers it expects around every message), and ignores every frame that does not follow it, without saying so.
"""
from aiohttp import WSMsgType, web

from core.recorder import RECORDER


async def listen(request, on_message=None):
    """Accept a socket. on_message(send, data) is called for each frame, where data is str or bytes and send is a coroutine function."""
    recorder = request.app[RECORDER]
    wanted = [p.strip() for p in request.headers.get('Sec-WebSocket-Protocol', '').split(',') if p.strip()]
    ws = web.WebSocketResponse(protocols=wanted)
    await ws.prepare(request)
    recorder.frame(request.path, 'open', None)

    async def send(data):
        recorder.frame(request.path, 'sent', data)
        await (ws.send_bytes(data) if isinstance(data, bytes) else ws.send_str(data))

    async for message in ws:
        if message.type in (WSMsgType.TEXT, WSMsgType.BINARY):
            recorder.frame(request.path, 'received', message.data)
            if on_message:
                await on_message(send, message.data)
    recorder.frame(request.path, 'closed', str(ws.close_code))
    return ws
