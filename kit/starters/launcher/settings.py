"""The launcher's settings, checked."""
import json
import re

WAYS = ('online', 'join', 'host')
PROTOCOLS = ('tcp', 'udp')


def load(path):
    with open(path, encoding='utf-8') as f:
        settings = json.load(f)
    wrong = problems(settings)
    if wrong:
        raise ValueError('; '.join(wrong))
    return settings


def ways_to_play(settings):
    """The ways that are switched on. What is not here should not be shown to the player at all."""
    return [w for w in WAYS if settings['ways_to_play'].get(w, {}).get('enabled')]


def problems(settings):
    """What is wrong with the settings, in plain words."""
    out = []
    if not settings.get('name'):
        out.append('the launcher has no name')
    if not re.fullmatch(r'\d+\.\d+\.\d+', settings.get('version', '')):
        out.append('the version should look like 1.2.3')
    ways = ways_to_play(settings)
    if not ways:
        out.append('no way to play is switched on')
    elif settings.get('default_way') not in ways:
        out.append(f'the default way to play has to be one that is switched on: {", ".join(ways)}')
    if 'online' in ways and not settings['ways_to_play']['online'].get('address'):
        out.append('online play is switched on, but has no address')
    if ('host' in ways) != ('join' in ways):
        out.append('hosting and joining only make sense together')
    return out + port_problems(settings.get('ports', []))


def port_problems(ports):
    out = [f"the port {p.get('name', p)} should have a protocol (tcp or udp) and a number from 1 to 65535" for p in ports
           if p.get('protocol') not in PROTOCOLS or not isinstance(p.get('port'), int) or not 1 <= p['port'] <= 65535]
    used = [(p.get('protocol'), p.get('port')) for p in ports]
    if len(set(used)) != len(used):
        out.append('two ports are the same')
    return out
