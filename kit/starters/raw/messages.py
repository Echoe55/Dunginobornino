"""What to answer. This is the file to change."""


def receive(data, reply, client):
    """Called with each piece of data that arrives. reply(bytes) answers the client it came from.

    TCP is a stream: one call can hold half a message, or several. Anything kept between calls goes in `client`, a dict of its own for each
    connection, or for each address with UDP.
    """
