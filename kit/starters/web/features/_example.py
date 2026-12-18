"""EXAMPLE, not loaded. Copy it to a file without the underscore.

A feature is one area of the service: login, friends, matchmaking, the shop. Say here where the shape of each answer came from, because
the next person cannot tell a measured answer from a guessed one:

  MEASURED:   a recording, a memory dump, a log, a file the game ships, or a value seen taking effect in the client
  DECOMPILED: read from the client's decompiled code (a last resort; say the function and build)
  INFERRED:   everything else
"""
from aiohttp import web

routes = web.RouteTableDef()


@routes.post('/login')
async def login(request):
    """INFERRED. Nothing confirms yet that the client reads 'displayName'."""
    body = await request.json()
    return web.json_response({'userId': '1', 'displayName': body.get('name', 'player')})
