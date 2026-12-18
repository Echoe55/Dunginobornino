"""Listens, records, and passes what arrives to messages.py."""
import asyncio
import json
import os
import time


class Recorder:
    def __init__(self, path):
        self.path = path
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.file = open(path, 'a', encoding='utf-8', newline='\n')

    def write(self, direction, port, peer, data=b''):
        self.file.write(json.dumps({'time': time.time(), 'direction': direction, 'port': port, 'peer': str(peer), 'hex': data.hex()}) + '\n')
        self.file.flush()


class Tcp(asyncio.Protocol):
    """One connection."""

    def __init__(self, port, receive, recorder):
        self.port, self.receive, self.recorder, self.client = port, receive, recorder, {}

    def connection_made(self, transport):
        self.transport, self.peer = transport, transport.get_extra_info('peername')
        print(f'connected     tcp {self.port}  {self.peer}', flush=True)
        self.recorder.write('open', self.port, self.peer)

    def reply(self, data):
        self.recorder.write('sent', self.port, self.peer, data)
        self.transport.write(data)

    def data_received(self, data):
        self.recorder.write('received', self.port, self.peer, data)
        self.receive(data, self.reply, self.client)

    def connection_lost(self, _error):
        self.recorder.write('closed', self.port, self.peer)


class Udp(asyncio.DatagramProtocol):
    """One port, shared by everyone who sends to it."""

    def __init__(self, port, receive, recorder):
        self.port, self.receive, self.recorder, self.clients = port, receive, recorder, {}

    def connection_made(self, transport):
        self.transport = transport

    def datagram_received(self, data, peer):
        if peer not in self.clients:
            print(f'first message udp {self.port}  {peer}', flush=True)
        self.recorder.write('received', self.port, peer, data)

        def reply(answer):
            self.recorder.write('sent', self.port, peer, answer)
            self.transport.sendto(answer, peer)
        self.receive(data, reply, self.clients.setdefault(peer, {}))


async def listen(settings, receive, recorder):
    """Open every port in the settings; returns the open ones so they can be closed."""
    loop, opened = asyncio.get_running_loop(), []
    for port in settings['tcp']:
        opened.append(await loop.create_server(lambda p=port: Tcp(p, receive, recorder), settings['bind'], port))
    for port in settings['udp']:
        transport, _ = await loop.create_datagram_endpoint(lambda p=port: Udp(p, receive, recorder), (settings['bind'], port))
        opened.append(transport)
    return opened
