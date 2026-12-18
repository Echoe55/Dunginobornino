"""Join codes: a host's addresses as something to paste into a chat.

A code holds every address that might work. It is not a secret and not encrypted: whoever has it can see the host's address.
"""
import ipaddress
import zlib

VERSION = 1
LETTERS = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'        # no I, L, O or U, which get mistaken for others
MISREAD = str.maketrans('ILO', '110')
GROUP, MOST_ADDRESSES, CHECK_BYTES = 5, 8, 2
NOT_A_CODE = 'That does not look like a join code. Copy it again, all of it.'


class BadCode(ValueError):
    """The text is what to show the player."""


def checksum(data):
    return (zlib.crc32(data) & 0xffff).to_bytes(CHECK_BYTES, 'big')


def to_letters(data):
    bits = ''.join(f'{b:08b}' for b in data)
    bits += '0' * (-len(bits) % 5)
    return ''.join(LETTERS[int(bits[i:i + 5], 2)] for i in range(0, len(bits), 5))


def from_letters(text):
    bits = ''.join(f'{LETTERS.index(c):05b}' for c in text)
    return bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits) - 7, 8))


def make(addresses):
    """The code for [(address, port)], best first."""
    if not 1 <= len(addresses) <= MOST_ADDRESSES:
        raise ValueError(f'a code holds 1 to {MOST_ADDRESSES} addresses')
    data = bytes([VERSION, len(addresses)])
    for address, port in addresses:
        raw = ipaddress.ip_address(address).packed
        data += bytes([len(raw)]) + raw + port.to_bytes(2, 'big')
    text = to_letters(data + checksum(data))
    return '-'.join(text[i:i + GROUP] for i in range(0, len(text), GROUP))


def read(code):
    """[(address, port)] from a code, however it was pasted. Raises BadCode."""
    text = ''.join(c for c in code.upper().translate(MISREAD) if c.isalnum())
    if not text or any(c not in LETTERS for c in text):
        raise BadCode(NOT_A_CODE)
    raw = from_letters(text)
    data, check = raw[:-CHECK_BYTES], raw[-CHECK_BYTES:]
    if len(data) < 2 or checksum(data) != check:
        raise BadCode(NOT_A_CODE)
    if data[0] != VERSION:
        raise BadCode('That code is from a different version. You and the host both need the newest one.')
    out, at = [], 2
    for _ in range(data[1]):
        size = data[at]
        address, port = data[at + 1:at + 1 + size], data[at + 1 + size:at + 3 + size]
        out.append((str(ipaddress.ip_address(address)), int.from_bytes(port, 'big')))
        at += 3 + size
    return out
