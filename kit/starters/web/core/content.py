"""Content: one hero, map, mode or item, kept apart from shared code and from every other piece of content.

Shared code never names a piece of content. It asks what the content DOES (a trait) or tells it what happened (an event):

    content = registry['some_id']
    damage = content.on_damage(damage)              # an event, which by default changes nothing
    if content.traits.ignores_walls: ...            # a trait, which is off by default

A fix for one piece of content then cannot change another. To add a rule for one piece of content:
  1. Is there a trait or event for it already? Set or override it in that content's own file in content/.
  2. If not, add one here, named after the BEHAVIOUR and never after the content, with a default that changes nothing.
Two pieces of content with similar code is fine, and better than one shared list that names them both.

kit/tools/code_quality.py checks this ("separation").
"""
import dataclasses
import importlib
import pkgutil


@dataclasses.dataclass(frozen=True)
class Traits:
    """What a piece of content asks of shared code. Every field must default to "nothing special"."""


class Content:
    """Base for one piece of content. Every event must do nothing unless overridden."""
    id = ''
    traits = Traits()


def load(package):
    """{id: Content} from every module in a content package. A name starting with _ is an example and is not loaded."""
    registry = {}
    for m in pkgutil.iter_modules(package.__path__):
        if m.name.startswith('_'):
            continue
        item = importlib.import_module(f'{package.__name__}.{m.name}').CONTENT
        if not item.id or item.id in registry:
            raise ValueError(f'{m.name}: the content id {item.id!r} is empty or already used')
        registry[item.id] = item
    return registry
