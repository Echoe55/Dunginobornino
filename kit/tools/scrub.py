"""Takes passwords, login tokens and the player's account name out of text, before it is sent to anyone or committed.

It knows the usual shapes of a secret and not every one, so a person still looks over what comes out.
"""
import os
import re

# a quote may have backslashes before it: JSON inside JSON is what most logs of web traffic hold
SECRETS = [
    (re.compile(r'eyJ[\w-]+\.[\w-]+\.[\w-]*'), '<token>'),                                   # a JWT
    (re.compile(r'(?i)(\bbearer\s+|\bbasic\s+)[\w.~+/=-]{8,}'), r'\1<token>'),
    (re.compile(r'(?i)([\w-]*(?:password|passwd|secret|token|ticket|api_?key|session_?id|authorization|cookie)\\*"?\s*[:=]\s*\\*"?)[^\s"\\&,;}<]{4,}'), r'\1<removed>'),
]


def clean(text, account=None):
    """Text without secrets or the name of the account it came from."""
    for pattern, instead in SECRETS:
        text = pattern.sub(instead, text)
    account = account or os.path.basename(os.path.expanduser('~'))
    return re.sub(rf'(?i)([\\/](?:users|home)[\\/]+){re.escape(account)}(?=[\\/]|\b)', r'\1<player>', text)
