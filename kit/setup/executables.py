"""Reads the headers of a program: Windows (PE), Linux (ELF) or macOS (Mach-O). Any of them can be read on any system."""
import collections
import math
import os
import struct

EXECUTE_FLAG_PE, EXECUTE_FLAG_ELF, EXECUTE_FLAG_MACHO = 0x20000000, 1, 4
PACKED_ENTROPY = 7.2            # ordinary x64 code measures about 6.0 to 6.6
SAMPLE_BYTES, SAMPLES = 256 * 1024, 4
SMALLEST_CODE = 4096
MACHO_64, MACHO_FAT = b'\xcf\xfa\xed\xfe', b'\xca\xfe\xba\xbe'
MACHO_SEGMENT_64 = 0x19
MAX_FAT_SLICES = 8              # a Java class file starts with the same four bytes as a fat Mach-O, then a far larger number


def kind(path):
    """'pe', 'elf', 'macho' or None."""
    try:
        with open(path, 'rb') as f:
            head = f.read(8)
    except OSError:
        return None
    if head[:2] == b'MZ':
        return 'pe'
    if head[:4] == b'\x7fELF':
        return 'elf'
    if head[:4] == MACHO_64 or head[:4] == MACHO_FAT and int.from_bytes(head[4:8], 'big') <= MAX_FAT_SLICES:
        return 'macho'
    return None


def entropy(data):
    return -sum(n / len(data) * math.log2(n / len(data)) for n in collections.Counter(data).values())


def packed(path, code):
    """Notes on code that looks compressed or encrypted. code = [(name, offset, size)]"""
    out = []
    with open(path, 'rb') as f:
        for name, offset, size in code:
            if size < SMALLEST_CODE:
                continue
            best = 0.0
            for i in range(SAMPLES):
                f.seek(offset + max(0, size - SAMPLE_BYTES) * i // (SAMPLES - 1))
                best = max(best, entropy(f.read(min(SAMPLE_BYTES, size)) or b'\0'))
            if best > PACKED_ENTROPY:
                out.append(f'code section {name!r} has entropy {best:.2f}: packed or encrypted on disk (see "dump it from memory" in docs/playbook.md)')
    return out


def read_pe(path):
    import pefile
    pe = pefile.PE(path, fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_RESOURCE']])
    version = next(('.'.join(str(n) for n in (v.FileVersionMS >> 16, v.FileVersionMS & 0xffff, v.FileVersionLS >> 16, v.FileVersionLS & 0xffff))
                    for v in getattr(pe, 'VS_FIXEDFILEINFO', [])), None)
    dirs = pe.OPTIONAL_HEADER.DATA_DIRECTORY
    info = {'system': 'Windows', 'arch': {0x8664: 'x64', 0x14c: 'x86', 0xaa64: 'arm64'}.get(pe.FILE_HEADER.Machine, '?'),
            'dotnet': len(dirs) > 14 and dirs[14].VirtualAddress != 0, 'file_version': version,
            'code': [(s.Name.rstrip(b'\0').decode('latin1'), s.PointerToRawData, s.SizeOfRawData) for s in pe.sections if s.Characteristics & EXECUTE_FLAG_PE]}
    pe.close()
    return info


def read_elf(path):
    with open(path, 'rb') as f:
        head = f.read(64)
        wide, order = head[4] == 2, '<' if head[5] == 1 else '>'
        machine = struct.unpack_from(order + 'H', head, 18)[0]
        table = struct.unpack_from(order + ('Q' if wide else 'I'), head, 32 if wide else 28)[0]
        entry_size, count = struct.unpack_from(order + 'HH', head, 54 if wide else 42)
        f.seek(table)
        raw = f.read(entry_size * count)
    code = []
    for i in range(count):
        at = i * entry_size
        if wide:
            _, flags, offset, _, _, size = struct.unpack_from(order + 'IIQQQQ', raw, at)
        else:
            _, offset, _, _, size, _, flags = struct.unpack_from(order + '7I', raw, at)
        if flags & EXECUTE_FLAG_ELF:
            code.append((f'segment {i}', offset, size))
    return {'system': 'Linux', 'arch': {62: 'x64', 3: 'x86', 183: 'arm64', 40: 'arm'}.get(machine, '?'), 'code': code}


def read_macho(path):
    with open(path, 'rb') as f:
        start, head = 0, f.read(32)
        if head[:4] == MACHO_FAT:                   # several programs in one file: look at the first
            start = struct.unpack_from('>I', head, 16)[0]
            f.seek(start)
            head = f.read(32)
        cpu, _, _, _, length = struct.unpack_from('<5I', head, 4)
        commands = f.read(length)
    code, at = [], 0
    while at + 8 <= len(commands):
        command, size = struct.unpack_from('<II', commands, at)
        if command == MACHO_SEGMENT_64:
            name = commands[at + 8:at + 24].rstrip(b'\0').decode('latin1')
            offset, file_size = struct.unpack_from('<QQ', commands, at + 40)
            if struct.unpack_from('<I', commands, at + 60)[0] & EXECUTE_FLAG_MACHO:
                code.append((name, start + offset, file_size))
        if size < 8:
            break
        at += size
    return {'system': 'macOS', 'arch': {0x01000007: 'x64', 0x0100000c: 'arm64'}.get(cpu, '?'), 'code': code}


READERS = {'pe': read_pe, 'elf': read_elf, 'macho': read_macho}


def inspect(path):
    """What the program is and whether its code looks packed. Says why when it cannot tell."""
    try:
        info = READERS[kind(path)](path)
        return {**info, 'packed': packed(path, info['code'])}
    except Exception as e:          # a damaged or deliberately odd header must not stop the setup
        return {'note': f'could not read {os.path.basename(path)}: {e!r}'}
