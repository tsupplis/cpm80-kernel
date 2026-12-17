"""Boot the packaged V20 system on disposable PCE media."""

import argparse
from contextlib import contextmanager
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KERNEL = ROOT / 'kernel'
DFORM = ROOT / 'commands/dform'
REF = ROOT / 'media/ref'


class Console:
    """PCE monitor keyboard and VGA text memory for one disposable guest."""
    def __init__(self, process, folder):
        self.proc = process
        self.folder = folder

    def send(self, command):
        self.proc.stdin.write((command + '\n').encode())
        self.proc.stdin.flush()

    def wait(self, marker, prompt=False, timeout=20, at_cursor=False):
        limit = time.monotonic() + timeout
        screen = ''
        frame = self.folder / 'screen.bin'
        while time.monotonic() < limit and self.proc.poll() is None:
            frame.unlink(missing_ok=True)
            self.send(f'c 200000\nsave "{frame}" bin b800:0 fa0')
            while time.monotonic() < limit and self.proc.poll() is None:
                if frame.exists() and frame.stat().st_size == 4000:
                    break
                time.sleep(.02)
            else:
                break
            data = frame.read_bytes()
            screen = '\n'.join(data[i:i+160:2].decode('cp437') for i in range(0, 4000, 160))
            rows = screen.splitlines()
            text = '\n'.join(rows[:24])
            found = text.rstrip().endswith(marker) if at_cursor else marker in screen
            if found and (not prompt or text.rstrip().endswith('A>')):
                return screen
        raise AssertionError(f'Waiting for {marker!r}\n{screen}')

    def command(self, line):
        for char in line:
            keyname = {' ': 'Space', '.': 'Period', ':': '+Shift Semicolon -Shift', '=': 'Equal',
                       '$': '+Shift 4 -Shift', ',': 'Comma'}.get(char, char)
            self.send(f'key {keyname}\nc 10000')
        self.send('key Return')



def attach_roms(folder):
    roms = Path(os.environ.get('PCE_ROM_DIR', ROOT / 'media/rom')).resolve()
    if not roms.is_dir():
        raise SystemExit('Supply the PCE ROMs in media/rom/ or set PCE_ROM_DIR')
    # Hard-disk interchange boots three guests in the same disposable folder.
    link = folder / 'rom'
    if link.resolve() != roms:
        link.symlink_to(roms)


@contextmanager
def guest(folder):
    with (folder / 'pce.log').open('wb') as log:
        proc = subprocess.Popen(['pce-ibmpc', '-c', 'test.cfg', '-t', 'null', '-g', 'vga'],
                                cwd=folder, stdin=subprocess.PIPE, stdout=log, stderr=log)
        console = Console(proc, folder)
        try:
            yield console
        finally:
            if proc.poll() is None:
                console.send('q')
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def run_case(folder, direct, names, key, expected, format_floppy=None, hd_stage=None,
             hd_geometry=None, cpm86=None, pip86=None, system80=None, cpu=None, timeout=20,
             extra=None, after=None, boot_name='CPM.SYS', attributed=()):
    def run(*args):
        subprocess.run(args, cwd=folder, check=True, stdout=subprocess.PIPE)

    (folder / 'diskdefs').write_bytes((ROOT / 'media/diskdefs').read_bytes())
    run(sys.executable, ROOT / 'tools/pack_floppy_320.py', 'logical.img', '--boot', DFORM / 'bootsect.bin',
        '--loader', DFORM / 'loader.bin', '--format', 'cpm86-320')
    files = {boot_name: direct or KERNEL / 'cpmboot.sys',
             'CPM80.SYS': system80 or KERNEL / 'cpm80.sys',
             'CPM86.SYS': cpm86 or REF / 'cpm.sys',
             'CCPM86.SYS': REF / 'ccpm.sys'}
    for name in (boot_name, *names):
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', files[name], '0:' + name)
    for name, data in (extra or {}).items():
        (folder / 'extra.bin').write_bytes(data)
        dest = name if ':' in name else '0:' + name
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', 'extra.bin', dest)
    # Run an 8080 transient through BDOS, then jump to zero for a warm boot.
    # SAVE will write these exact two records back from the transient area.
    direct80 = direct == KERNEL / 'cpm80.sys' and not cpu
    if direct80:
        code = bytes.fromhex('11 0b 01 0e 09 cd 05 00 c3 00 00')
        probe = (code + b'WARM BOOT TEST$').ljust(256, b'.')
        (folder / 'probe.com').write_bytes(probe)
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', 'probe.com', '0:PROBE.COM')
        # Zero the whole CCP slot and the six BDOS serial bytes that the CCP
        # checks (0E100h-0EA05h), then warm boot. The CCP must be restored.
        clobber = bytes.fromhex('11 1d 01 0e 09 cd 05 00 21 00 e1 36 00 23 7c fe ea c2 0b 01'
                                ' 7d fe 06 c2 0b 01 c3 00 00') + b'CCP CLOBBERED$'
        (folder / 'clobber.com').write_bytes(clobber.ljust(128, b'\x1a'))
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', 'clobber.com', '0:CLOBBER.COM')
        for name in ('edit80', 'field80', 'status80'):
            shutil.copyfile(ROOT / f'tests/{name}.asm', folder / f'{name}.asm')
            run('tnylpo', '-n', ROOT / 'dev/mac80.com', name)
            run('pcdev_hexcom', name)
            run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', name + '.com', '0:' + name + '.COM')
        # Output a byte stream directly via CBIOS CONOUT (WBOOT+9).
        # Wait in BDOS console input so the monitor can inspect attributes.
        shutil.copyfile(KERNEL.parent / 'tests/vt52.asm', folder / 'video.asm')
        run('tnylpo', '-n', KERNEL.parent / 'dev/mac80.com', 'video')
        # Build VIDEO.COM in the guest and compare its program bytes after shutdown.
        subprocess.run(['pcdev_hexcom', 'video'], cwd=folder, check=True,
                       env=dict(os.environ, HEXCOM_NO_PAD='1'), stdout=subprocess.PIPE)
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', 'video.hex', '0:VIDEO.HEX')
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img',
            KERNEL.parent / 'commands/hexcom/hexcom.com', '0:HEXCOM.COM')
    if hd_stage:
        pip = KERNEL.parent / 'commands/pip/pip.com' if direct80 else pip86
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', pip, '0:' + pip.name.upper())
        (folder / 'sample.txt').write_bytes(b'DR VOLUME INTERCHANGE OK\r\n\x1a')
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', 'sample.txt', '0:SAMPLE.TXT')
    if format_floppy:
        run('psi', '-n', str(format_floppy), '-F', '165', '-o', 'target.psi')
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img',
            KERNEL.parent / 'commands/dform/dform.com', '0:DFORM.COM')
    if attributed:
        image = folder / 'logical.img'
        data = bytearray(image.read_bytes())
        found = set()
        for i in range(4096, 6144, 32):
            name = bytes(data[i+1:i+12])
            if data[i] == 0 and name in attributed:
                found.add(name)
                for j in range(i+1, i+9):
                    data[j] |= 0x80
        assert found == set(attributed)
        image.write_bytes(data)
    run(sys.executable, ROOT / 'tools/pack_floppy_order.py', 'twist', 'logical.img', 'boot.img')
    cfg = (ROOT / 'media/cpm80.cfg').read_text()
    if boot_name == 'CCPM.SYS' or 'CCPM86.SYS' in names:
        cfg = re.sub(r'(ram\s*\{[^}]*size\s*=\s*)\d+K', r'\g<1>640K', cfg)
    if cpu:
        cfg = re.sub(r'(cpu\s*\{\s*model\s*=\s*)"[^"]*"', rf'\1"{cpu}"', cfg)
    attach_roms(folder)
    if format_floppy:
        cfg += '\ndisk { drive=1 type="auto" file="target.psi" }\n'
    if hd_geometry:
        cyl, heads, sectors = hd_geometry
        cfg = re.sub(r'floppy_disk_drives\s*=\s*\d+', 'floppy_disk_drives = 2', cfg)
        cfg += f'\ndisk {{ drive=128 type="image" file="hard.img" c={cyl} h={heads} s={sectors} }}\n'
    (folder / 'test.cfg').write_text(cfg + '\ndisk { drive=0 type="auto" file="boot.img" }\n')
    with guest(folder) as console:
        wait, send, command = console.wait, console.send, console.command
        if key:
            wait('Select 1 or 2', timeout=timeout)
            if key != 'timeout':
                send('key ' + key)
        # A filename announcement precedes the first payload read. Require
        # the selected OS to finish initialization and reach the prompt.
        screen = wait(expected, prompt=expected in ('Console=0', 'Memory (Kb)'), timeout=timeout)
        if expected == 'Console=0':
            assert 'Concurrent CP/M' in screen, screen
        if expected == 'Memory (Kb)':
            assert 'Console=0' not in screen and 'CP/M-80 V2.2 U0' not in screen, screen
        if after:
            after(console, screen)
        if not key:
            assert 'Select 1 or 2' not in screen, screen
        if expected == 'CP/M-80 V2.2 U0':
            screen = wait('A>', prompt=True)
            rows = [row.rstrip() for row in screen.splitlines()[:24]]
            load = 'Loading CPM.SYS' if direct80 else 'Loading CPM80.SYS'
            loader_row = next((i for i, row in enumerate(rows) if row.startswith(load)), None)
            assert loader_row is not None, screen
            if not direct80:
                assert any(row.startswith('Loading CPM.SYS') for row in rows[:loader_row]), screen
                assert rows[loader_row] == 'Loading CPM80.SYS...', screen
                if key:
                    assert 'Select 1 or 2:' in screen, screen
            banner = 'CP/M-80 for the IBM PC and IBM PC XT  Version 2.2'
            signon = rows.index(banner)
            assert signon == loader_row + 2 and rows[signon-1] == '', screen
            assert rows[signon+1:signon+4] == ['Copyright (C) 1976-1980, Digital Research', '', 'A>'], screen
            assert 'Hardware Supported' not in screen, screen
            frame = (folder / 'screen.bin').read_bytes()
            title = (' ' + expected).encode('ascii')
            assert frame[3840:3840+len(title)*2:2] == title, 'status text'
            assert frame[3841:3841+len(title)*2:2] == bytes([14])*len(title), 'status colour'
            command('dir')
            wait('CPM      SYS', prompt=True)
        if direct80:
            # Printer echo must leave the screen cursor in sync.
            for name in ('+Ctrl p -Ctrl', 'a', 'b', 'Left', 'c', '+Ctrl p -Ctrl'):
                send('key ' + name + '\nc 20000')
            wait('A>acb', at_cursor=True, timeout=6)
            send('key +Ctrl u -Ctrl\nc 20000')
            # Fill the CCP buffer without Return. An extra key must be
            # ignored, and deletion must free exactly one character.
            for keyname in ['x'] * 125 + ['y', 'z', 'q', 'Backspace', 'b']:
                send('key ' + keyname + '\nc 20000')
            wait('xxxyb', at_cursor=True)
            # Fill the final slot by insertion. The CCP must still await Return.
            for name in ('Backspace', 'Left', 'c', 'q'):
                send('key ' + name + '\nc 20000')
            wait('xxxcy', at_cursor=True)
            send('key +Ctrl u -Ctrl\nc 20000')
            command('field80')
            wait('FIELDS>', at_cursor=True)
            for name in ('a', 'b', 'c', 'd', 'a', 'b', 'd', 'Left', 'c', 'b', 'c', 'd', 'Home', 'a', 'z'):
                send('key ' + name + '\nc 28000')
            wait('FIELDS OK', prompt=True, timeout=6)
            command('status80')
            screen = wait('STATUS>', at_cursor=True)
            assert screen.splitlines()[24].strip() == 'CP/M-80 V2.2 U12', screen
            send('key k')
            wait('STATUS OK', prompt=True, timeout=6)
            command('edit80')
            wait('APP INPUT>', at_cursor=True)
            for name in ('a', '+Ctrl c -Ctrl', 'b', 'Return'):
                send('key ' + name + '\nc 20000')
            wait('APP INPUT OK', prompt=True)
            for name in ('t', 'e', 's', 't'):
                send('key ' + name + '\nc 20000')
            wait('A>test', at_cursor=True)
            send('key +Ctrl c -Ctrl')
            wait('WBOOT VECTOR OK', prompt=True)
            for user in (15, 3, 0):
                command(f'user {user}')
                status = f' CP/M-80 V2.2 U{user}'
                # Check the whole status row so a stale tens/units digit,
                # a clock or a date cannot hide behind a prefix match.
                screen = wait(status, prompt=True)
                assert screen.splitlines()[24].rstrip() == status, screen
                frame = (folder / 'screen.bin').read_bytes()
                assert frame[3841:3841+2*len(status):2] == bytes([14])*len(status)
            command('clobber')
            wait('CCP CLOBBERED', prompt=True)
            # Looking up a transient uses the restored CCP and BDOS serial bytes.
            command('probe')
            wait('WARM BOOT TEST', prompt=True)
            command('save 1 copy.com')
            wait('save 1 copy.com', prompt=True)
            command('dir copy.com')
            wait('COPY     COM')
            command('hexcom video')
            wait('RECORDS WRITTEN', prompt=True)
            command('video')
            wait('VT52 READY')
            frame = (folder / 'screen.bin').read_bytes()
            def cell(row, column):
                i = 2 * (80 * row + column)
                return frame[i:i+2]
            assert cell(5, 10) == b'X\x0e' and cell(5, 11) == b'Y\x07'
            assert cell(1, 0) == b'Z\x0e' and cell(23, 79) == b'Q\x07'
            assert frame[3840::2].rstrip() == b' CP/M-80 V2.2 U17'
            send('key Return')
            wait('VT52 DONE', prompt=True)
        if hd_stage:
            if hd_stage == 'reject':
                command('dir c:')
                wait('Select')
            elif hd_stage == 'seed':
                command('pip c:v20read.txt=a:sample.txt')
                wait('pip c:v20read.txt=a:sample.txt', prompt=True)
                command('type c:v20read.txt')
            elif hd_stage == 'copy':
                command('type c:v20read.txt')
                wait('DR VOLUME INTERCHANGE OK', prompt=True)
                command('pip c:v20out.txt=c:v20read.txt')
                wait('pip c:v20out.txt=c:v20read.txt', prompt=True)
                command('type c:v20out.txt')
            else:
                command('type c:v20out.txt')
            if hd_stage != 'reject':
                wait('DR VOLUME INTERCHANGE OK', prompt=True)
        if format_floppy:
            command('dform c:')
            wait('USAGE: DFORM drive: { [options] ... }', prompt=True)
            command('dform b:' if format_floppy == 320 else f'dform b: [{format_floppy}] [v')
            wait(f'Erase {format_floppy}K floppy B: (Y/N)?')
            send('key n')
            wait('Cancelled.', prompt=True)
            command('dform b:' if format_floppy == 320 else f'dform b: [{format_floppy}]')
            # Wait for the new prompt, beyond the previous cancellation.
            wait(f'Erase {format_floppy}K floppy B: (Y/N)?', at_cursor=True)
            send('key y')
            wait('Format complete. Verified.', prompt=True, timeout=180)
    if direct80:
        run(sys.executable, ROOT / 'tools/pack_floppy_order.py', 'untwist', 'boot.img', 'result.img')
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'result.img', '0:COPY.COM', 'copy.com')
        assert (folder / 'copy.com').read_bytes() == probe, 'SAVE payload differs'
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'result.img', '0:VIDEO.COM', 'guest.com')
        program = (folder / 'video.com').read_bytes()
        actual = (folder / 'guest.com').read_bytes()
        assert actual.startswith(program) and len(actual) == (len(program)+127)//128*128, 'HEXCOM output'
    if format_floppy:
        run('psi', 'target.psi', '-O', 'raw', '-o', 'formatted.img')
        data = (folder / 'formatted.img').read_bytes()
        track = bytearray([0xe5]) * 4096
        boot = (DFORM / 'bootsect.bin').read_bytes()
        loader = (DFORM / 'loader.bin').read_bytes()
        track[:len(boot)] = boot
        if format_floppy == 320:
            track[511] = 1
        else:
            track[510:512] = bytes([1, format_floppy // 10])
        track[0x900:0x900+len(loader)] = loader
        assert data == track + bytes([0xe5]) * (format_floppy*1024-4096), 'Formatted disk differs'


def check_large(folder, original, cpm86, pip86):
    """Boot CP/M-80 from a volume above 8 MiB and copy a file past that mark.

    Returns False for a volume of 8 MiB or less. The disposable copy gets the
    selector, both kernels, both PIPs and a text file in its highest free
    blocks. Filler entries take every other free block except a window just
    below them, so PIP must allocate its copy above record 65535.
    """
    img = bytearray(original)
    mbr = img[:512]
    part = next(mbr[i:i+16] for i in range(446, 510, 16) if mbr[i+4] == 0xdb)
    heads, spt = part[5] + 1, part[6] & 63
    cylinder = (part[2] & 192) * 4 + part[3]
    label = bytes(img[(cylinder*heads*spt+3)*512:][:512])
    word = lambda at: int.from_bytes(label[at:at+2], 'little')
    bsh, exm, dsm, drm, off = label[43], label[45], word(46), word(48), word(54)
    if (dsm + 1) << bsh <= 65536:
        return False
    bs = 128 << bsh
    limit = 65536 >> bsh                # first block past 8 MiB
    span = (exm + 1) * 128              # records per directory entry
    base = off * spt * 512
    dirent = lambda i: img[base+i*32:base+i*32+32]
    key = lambda name: name.split('.')[0].ljust(8).encode() + name.split('.')[1].ljust(3).encode()

    def matches(e, name):
        return e[0] == 0 and bytes(c & 0x7f for c in e[1:12]) == key(name)

    files = {'CPM.SYS': (KERNEL / 'cpmboot.sys').read_bytes(), 'CPM80.SYS': (KERNEL / 'cpm80.sys').read_bytes(),
             'CPM86.SYS': cpm86.read_bytes(), 'PIP.COM': (ROOT / 'commands/pip/pip.com').read_bytes(),
             'PIP.CMD': pip86.read_bytes(),
             'HIGH.DAT': b''.join(b'HIGH %05d large-volume record test line\r\n' % i for i in range(1000))}
    for i in range(drm + 1):
        if any(matches(dirent(i), name) for name in files):
            img[base+i*32] = 0xe5
    used = set(range(bin(int.from_bytes(label[50:52], 'big')).count('1')))
    slots = []
    for i in range(drm + 1):
        e = dirent(i)
        if e[0] == 0xe5:
            slots.append(i)
        else:
            used.update(int.from_bytes(e[16+j:18+j], 'little') for j in range(0, 16, 2))
    free = [b for b in range(1, dsm + 1) if b not in used]

    def place(name, records, blocks):
        per = (span << 7) // bs
        for k in range(0, len(blocks), per):
            recs = min(span, records - (k // per) * span)
            ext = (k // per) * (exm + 1) + (recs - 1) // 128
            e = bytearray(32)
            e[1:12] = key(name)
            e[12], e[14], e[15] = ext & 31, ext >> 5, (recs - 1) % 128 + 1
            for j, b in enumerate(blocks[k:k+per]):
                e[16+j*2:18+j*2] = b.to_bytes(2, 'little')
            i = slots.pop(0)
            img[base+i*32:base+i*32+32] = e

    top = []
    for name, data in files.items():
        data = data.ljust(-(-len(data) // 128) * 128, b'\x1a')
        count = -(-len(data) // bs)
        blocks, free = free[-count:], free[:-count]
        top += blocks
        for k, b in enumerate(blocks):
            at = base + b * bs
            img[at:at+bs] = data[k*bs:(k+1)*bs].ljust(bs, b'\x1a')
        place(name, len(data) // 128, blocks)
    copy_blocks = 2 * -(-len(files['HIGH.DAT']) // bs)
    window, filler = free[-copy_blocks:], free[:-copy_blocks]
    assert window and min(window) >= limit and min(top) >= limit, 'volume too full for the 8 MiB test'
    per_file = (512 // (exm + 1) - 1) * ((span << 7) // bs)
    for n in range(0, len(filler), per_file):
        chunk = filler[n:n+per_file]
        place(f'FILL{n // per_file}.DAT', len(chunk) * (bs // 128), chunk)

    def read(image, name):
        entries = sorted((e[14]*32 + e[12], e) for e in (image[base+i*32:base+i*32+32] for i in range(drm + 1)) if matches(e, name))
        data, blocks = b'', []
        for ext, e in entries:
            records = (ext & exm) * 128 + e[15]
            own = [int.from_bytes(e[16+j:18+j], 'little') for j in range(0, 16, 2)][:-(-records * 128 // bs)]
            blocks += own
            data += b''.join(image[base+b*bs:base+(b+1)*bs] for b in own)[:records*128]
        return data, blocks

    (folder / 'hard.img').write_bytes(img)
    attach_roms(folder)
    cfg = (ROOT / 'media/cpm80.cfg').read_text()
    cfg = re.sub(r'boot\s*=\s*0', 'boot = 128', cfg, count=1)
    cfg = re.sub(r'(ram\s*\{.*?size\s*=\s*)\d+K', r'\g<1>640K', cfg, flags=re.S)
    cfg += f'\ndisk {{ drive=128 type="image" file="hard.img" c={len(img)//(heads*spt*512)} h={heads} s={spt} }}\n'
    (folder / 'test.cfg').write_text(cfg)
    expected = files['HIGH.DAT'].ljust(-(-len(files['HIGH.DAT']) // 128) * 128, b'\x1a')
    for choice, target in (('1', 'COPY.DAT'), ('2', 'BACK.DAT')):
        source = 'high.dat' if choice == '1' else 'copy.dat'
        with guest(folder) as console:
            console.wait('Select 1 or 2', timeout=30)
            console.send('key ' + choice)
            screen = console.wait('C>', timeout=40, at_cursor=True)
            if choice == '2':
                assert 'Loading CPM86.SYS...' in [row.rstrip() for row in screen.splitlines()], screen
            console.command(f'pip {target.lower()}={source}')
            console.wait('C>', timeout=120, at_cursor=True)
        result = (folder / 'hard.img').read_bytes()
        data, blocks = read(result, target)
        assert data == expected, f'{target} differs'
        assert min(blocks) >= limit, f'{target} was not written above 8 MiB'
    start = cylinder * heads * spt * 512
    end = 512 * (int.from_bytes(part[8:12], 'little') + int.from_bytes(part[12:16], 'little'))
    assert result[:start] == img[:start] and result[end:] == img[end:], 'Data outside the partition changed'
    return True



def check_media(folder, size, minimum_ram=False):
    """Boot the shipped pair using the distributed machine configuration.

    Copy both images before writing. Copy ED from B to A in the guest and
    read it back independently with the source project's cpmtools geometry.
    """
    root = KERNEL.parent
    for name in (f'cpm80-{size}.img', f'cpm80-{size}-dev.img'):
        shutil.copyfile(root / 'media' / name, folder / name)
    shutil.copyfile(root / 'media/diskdefs', folder / 'diskdefs')
    attach_roms(folder)
    cfg = (root / 'media/cpm80.cfg').read_text()
    if minimum_ram:
        cfg, count = re.subn(r'(ram\s*\{[^}]*\bsize\s*=\s*)\d+K', r'\g<1>80K', cfg)
        assert count == 1, 'Expected one RAM definition in cpm80.cfg'
    cfg += f'\ndisk {{ drive=0 type="auto" file="cpm80-{size}.img" }}\n'
    cfg += f'disk {{ drive=1 type="auto" file="cpm80-{size}-dev.img" }}\n'
    (folder / 'test.cfg').write_text(cfg)
    with guest(folder) as console:
        console.wait('CP/M-80 V2.2 U0', prompt=True)
        # Ctrl-C must discard a partial CCP command without waiting for Return.
        for key in ('t', 'e', 's', 't'):
            console.send('key ' + key + '\nc 20000')
        console.wait('A>test', at_cursor=True)
        console.send('key +Ctrl c -Ctrl')
        screen = console.wait('A>test^C', prompt=True)
        assert [row.strip() for row in screen.splitlines() if row.strip()][-3:-1] == [
            'A>test^C', 'A>'], screen
        # Insert a missing character in the middle, then recall and execute.
        for key in ('v', 'e', '8', '0', 'Left', 'Left', 'r'):
            console.send('key ' + key + '\nc 20000')
        console.wait('A>ver80', at_cursor=True)
        console.send('key Return')
        console.wait('TPA Size (58.2K)', prompt=True)
        console.send('key Up')
        console.wait('A>ver80', at_cursor=True)
        console.send('key Return')
        screen = console.wait('TPA Size (58.2K)', prompt=True)
        rows = [row.rstrip() for row in screen.splitlines()]
        start = rows.index('CP/M BDOS Version (2.2)')
        assert rows[start:start+5] == [
            'CP/M BDOS Version (2.2)', 'Machine (8080)',
            'BDOS Address (0xEA00)', 'BIOS Address (0xF800)', 'TPA Size (58.2K)',
        ], screen
        console.command('help80 user')
        console.wait('The USER command sets the current user number.')
        console.wait('HELP80>', at_cursor=True)
        console.command('')
        console.wait('A>', prompt=True)
        console.command('dir b:')
        console.wait('MAC80    COM', prompt=True)
        console.command('b:pip a:medtest.com=b:ed.com')
        console.wait('b:pip a:medtest.com=b:ed.com', prompt=True, timeout=60)
        if size == 320 and not minimum_ram:
            # Exercise SID's relocation, file load, memory display and warm boot.
            console.command('b:sid80 b:hexcom.com')
            screen = console.wait('#', at_cursor=True)
            assert 'SID VERS 1.4' in screen, screen
            console.command('d100')
            header = (root / 'commands/hexcom/hexcom.com').read_bytes()[:3]
            console.wait('0100: ' + header.hex(' ').upper())
            console.wait('#', at_cursor=True)
            console.command('g0')
            console.wait('A>', prompt=True)
        if size == 320:
            # Time varies by host. Check the actual B: sector transfers while
            # loading BASIC, including the single-sector path on an 80K PC.
            console.send('log int 13 1')
            console.command('b:mbasic80')
            screen = console.wait('Ok', at_cursor=True)
            assert 'BASIC-80 Rev.' in screen, screen
            trace = (folder / 'pce.log').read_text(errors='replace')
            reads = re.findall(r'int 13 \[AX=02([0-9A-F]{2}) BX=\w+ CX=\w+ DX=\w\w01\b', trace)
            assert reads, 'No reads from BIOS drive B while loading BASIC'
            sectors = ((root / 'dev/mbasic80.com').stat().st_size + 511) // 512
            if minimum_ram:
                assert set(reads) == {'01'} and len(reads) < 2 * sectors, reads
            else:
                assert '08' in reads and len(reads) < sectors, reads
    data = folder / f'cpm80-{size}.img'
    if size == 320:
        logical = folder / 'logical.img'
        subprocess.run([sys.executable, root / 'tools/pack_floppy_order.py', 'untwist', data, logical], check=True)
        data = logical
    subprocess.run(['cpmcp', '-T', 'raw', '-f', f'cpm86-{size}', data, '0:MEDTEST.COM', 'medtest.com'],
                   cwd=folder, check=True)
    expected = (root / 'commands/ed/ed.com').read_bytes()
    actual = (folder / 'medtest.com').read_bytes()
    assert actual.startswith(expected) and len(actual)-len(expected) < 128, f'{size}K B: to A: copy'


def check_list_echo():
    """Compare screen text and returned input for both function 10 readers."""
    def exercise(c, screen):
        c.command('echo80')
        for prompt in ('PLAIN>', 'EDIT>'):
            c.wait(prompt, at_cursor=True, timeout=6)
            for key in ('+Ctrl p -Ctrl', 'a', 'b', 'Backspace', 'c', '+Ctrl p -Ctrl', 'Return'):
                c.send('key ' + key + '\nc 28000')
        screen = c.wait('RESULT=ac', prompt=True, timeout=6)
        lines = [row.rstrip() for row in screen.splitlines()[:24]]
        i = lines.index('A>echo80')
        assert lines[i+1:i+5] == ['PLAIN>ac', 'RESULT=ac', 'EDIT>ac', 'RESULT=ac'], screen
        # The original reader prints accepted keystrokes, the enhanced one
        # echoes its backspaces and repaint. Direct LIST sends only to LPT1.
        assert (c.folder / 'printer.txt').read_bytes() == b'abcab\b\ba \bc!'

    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / 'echo80.asm').write_bytes((ROOT / 'tests/echo80.asm').read_bytes())
        for cmd in (('tnylpo', '-n', ROOT / 'dev/mac80.com', 'echo80'), ('pcdev_hexcom', 'echo80')):
            subprocess.run(cmd, cwd=d, check=True, stdout=subprocess.PIPE, timeout=15)
        run_case(d, KERNEL / 'cpm80.sys', (), None, 'A>', cpu='v20',
                 extra={'ECHO80.COM': (d / 'echo80.com').read_bytes()}, after=exercise)
    print('PASS Ctrl-P fallback, enhanced editing and direct LIST', flush=True)


def check_relogin():
    """The replacement adds a file that owns a previously free block."""
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / 'relogin.asm').write_bytes((ROOT / 'tests/relogin.asm').read_bytes())

        def run(*args):
            subprocess.run(args, cwd=d, check=True, timeout=15, stdout=subprocess.PIPE)

        run('tnylpo', '-n', ROOT / 'dev/mac80.com', 'relogin')
        run('pcdev_hexcom', 'relogin')
        extra = {'RELOGIN.COM': (d / 'relogin.com').read_bytes()}

        def swap(c, screen):
            c.command('relogin')
            c.wait('SWAP>', at_cursor=True, timeout=6)
            (d / 'other.img').write_bytes((d / 'logical.img').read_bytes())
            (d / 'fill').write_bytes(b'K' * 32768)
            run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'other.img', 'fill', '0:EXTRA.BIN')
            run(sys.executable, ROOT / 'tools/pack_floppy_order.py', 'twist', 'other.img', 'swap.img')
            c.send('m disk.id 0')
            c.send('m disk.eject 0')
            c.send('m disk.insert swap.img')
            c.send('key ' + key)
            screen = c.wait('RELOGIN ', prompt=True, timeout=6)
            assert 'RELOGIN OK' in screen, (mode, screen)
            c.command('dir')
            c.wait('EXTRA    BIN', prompt=True, timeout=6)

        for number, mode in enumerate(('select', 'default FCB', 'explicit FCB', 'wildcard'), 1):
            key = str(number)
            run_case(d, KERNEL / 'cpm80.sys', (), None, 'A>', cpu='v20', extra=extra, after=swap)
            print(f'PASS reset and relogin ({mode})', flush=True)


def check_build_outputs():
    """Failed builds must not leave the previous HEX or COM usable."""
    def build(c, screen):
        for line, marker in [('asm80 bad', 'UNDEF'), ('hexcom wrong', 'CHECKSUM ERROR'),
                             ('asm80 okay', 'END OF ASSEMBLY'), ('hexcom okay', 'RECORDS WRITTEN 01'),
                             ('asm80 absent', 'NO SOURCE FILE PRESENT'),
                             ('hexcom missing', 'CANNOT OPEN SOURCE FILE')]:
            c.command(line)
            screen = c.wait('A>' + line, prompt=True)
            assert marker in screen.rsplit('A>' + line, 1)[1], screen

    old_hex = b':03010000C3000039\r\n:00000001FF\r\n\x1a'
    old_com = bytes(range(210))
    extra = {'ASM80.COM': (ROOT / 'commands/asm80/asm80.com').read_bytes(),
             'HEXCOM.COM': (ROOT / 'commands/hexcom/hexcom.com').read_bytes(),
             'BAD.ASM': b'\tMVI\tA,UNDEF\r\n\tEND\r\n\x1a', 'BAD.HEX': old_hex,
             'WRONG.HEX': old_hex.replace(b'0039', b'0038'), 'WRONG.COM': old_com,
             'OKAY.ASM': b'\tORG\t100H\r\n\tDB\t12H\r\n\tEND\r\n\x1a',
             'OKAY.HEX': old_hex, 'OKAY.COM': old_com,
             'ABSENT.HEX': old_hex, 'MISSING.COM': old_com}
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        run_case(d, KERNEL / 'cpm80.sys', (), None, 'A>', cpu='v20', extra=extra, after=build)
        subprocess.run([sys.executable, ROOT / 'tools/pack_floppy_order.py', 'untwist',
                        'boot.img', 'after.img'], cwd=d, check=True, timeout=10)
        image = (d / 'after.img').read_bytes()
        names = [bytes(b & 127 for b in image[i+1:i+12])
                 for i in range(4096, 6144, 32) if image[i] == 0]
        assert b'BAD     HEX' not in names and b'WRONG   COM' not in names, names
        assert not any(n[8:] in (b'$HX', b'$CM') for n in names), names

        def read(name):
            subprocess.run(['cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'after.img', '0:' + name,
                            'out.bin'], cwd=d, check=True, timeout=10)
            return (d / 'out.bin').read_bytes()

        assert b'UNDEF' in read('bad.prn')
        assert read('okay.hex').split(b'\x1a')[0] == b':0101000012EC\r\n:0000000000\r\n'
        assert read('okay.com') == b'\x12'.ljust(128, b'\0')
        assert read('absent.hex') == old_hex and read('missing.com') == old_com
        print('PASS ASM80 and HEXCOM failed builds, successful replacements and missing inputs', flush=True)


def check_disk_errors():
    """Compare every byte after rejected operations and a writable control."""
    # Set T1 in the default FCB, call BDOS 30, then warm boot.
    attr = bytes.fromhex('21 65 00 7e f6 80 77 11 5c 00 0e 1e cd 05 00 c3 00 00')
    protect = bytes.fromhex('0e 1c cd 05 00')  # BDOS 28, protect current disk

    def rejected(c, screen):
        for name in ('=check.txt', 'c:=check.txt'):
            c.command('ren ' + name)
            c.wait(name.upper() + '?', prompt=True)
        line = 'ren moved.txt=check.txt extra'
        c.command(line)
        screen = c.wait('A>' + line, prompt=True)
        assert 'CHECK.TXT?' in screen.rsplit('A>' + line, 1)[1], screen
        c.command('protect check.txt')
        c.wait('Bdos Err On A: R/O', at_cursor=True)
        c.send('key Return')
        c.wait('Bdos Err On A: R/O', prompt=True)
        c.command('user 3')
        c.wait('CP/M-80 V2.2 U3', prompt=True)
        for line in ('dir c:', 'c:'):
            c.command(line)
            c.wait('Bdos Err On C: Select', at_cursor=True)
            c.send('key Return')
            screen = c.wait('A>' + line, prompt=True, timeout=6)
            assert screen.splitlines()[24].strip() == 'CP/M-80 V2.2 U3', screen

    def writable(c, screen):
        c.command('ren moved.txt=check.txt')
        c.wait('A>ren moved.txt=check.txt', prompt=True)
        c.command('flag moved.txt')
        c.wait('A>flag moved.txt', prompt=True)

    for action in (rejected, writable):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            extra = {'CHECK.TXT': b'original\r\n\x1a', 'PROTECT.COM': protect + attr, 'FLAG.COM': attr}
            run_case(d, KERNEL / 'cpm80.sys', (), None, 'A>', cpu='v20', extra=extra, after=action)
            subprocess.run([sys.executable, ROOT / 'tools/pack_floppy_order.py', 'untwist',
                            'boot.img', 'after.img'], cwd=d, check=True, timeout=10)
            expected = bytearray((d / 'logical.img').read_bytes())
            if action is writable:
                # The only legal change is the name and T1 bit in this directory entry.
                i = next(i for i in range(4096, 6144, 32) if expected[i:i+12] == b'\0CHECK   TXT')
                expected[i+1:i+12] = b'MOVED   TXT'
                expected[i+9] |= 0x80
            assert (d / 'after.img').read_bytes() == expected, action.__name__
            print(f'PASS disk selection, rename and attributes ({action.__name__})', flush=True)


def check_batch_owner():
    """USER must survive a transient warm boot without taking the other user's queue."""
    def queue(*lines):
        return b''.join((bytes([len(line)]) + line).ljust(128, b'\0') for line in reversed(lines))

    # Print the single-digit user via BDOS 32, then jump to zero.
    who = bytes.fromhex('1e ff 0e 20 cd 05 00 c6 30 5f 0e 02 cd 05 00 c3 00 00')
    other = queue(b'USER 9')
    extra = {'$$$.SUB': queue(b'USER 3', b'WHO', b'USER 0', b'DIR CPM.SYS'),
             '3:$$$.SUB': other, 'WHO.COM': who}

    def done(c, screen):
        screen = c.wait('A: CPM      SYS', prompt=True)
        lines = [row.rstrip() for row in screen.splitlines()[:24] if row.strip()]
        assert lines[lines.index('A>USER 3'):] == [
            'A>USER 3', 'A>WHO', '3', 'A>USER 0', 'A>DIR CPM.SYS', 'A: CPM      SYS', 'A>'], screen
        assert screen.splitlines()[24].strip() == 'CP/M-80 V2.2 U0', screen
        # A prompt can precede a queued command. Wait for actual keyboard input.
        c.command('dir who.com')
        c.wait('WHO      COM', prompt=True, timeout=6)

    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        run_case(d, KERNEL / 'cpm80.sys', (), None, 'A: CPM      SYS', cpu='v20',
                 timeout=8, extra=extra, after=done)
        subprocess.run([sys.executable, ROOT / 'tools/pack_floppy_order.py', 'untwist',
                        'boot.img', 'after.img'], cwd=d, check=True, timeout=10)
        directory = (d / 'after.img').read_bytes()[4096:6144]
        owners = [directory[i] for i in range(0, len(directory), 32)
                  if directory[i] != 0xe5 and directory[i+1:i+12] == b'$$$     SUB']
        assert owners == [3], owners
        subprocess.run(['cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'after.img', '3:$$$.SUB', 'other.sub'],
                       cwd=d, check=True, timeout=10)
        assert (d / 'other.sub').read_bytes() == other
    print('PASS batch ownership across USER and warm boot', flush=True)


def check_command_tail():
    # Print the counted argument bytes at 0080h via BDOS 9.
    tail = bytes.fromhex('3a 80 00 5f 16 00 21 81 00 19 36 24 11 81 00 0e 09 cd 05 00 c3 00 00')

    def verify(c, screen):
        for line in ('tail one', '   tail  one   two', '  a:tail arg', '  tail'):
            c.command(line)
            echo = 'A>' + line
            screen = c.wait(echo, prompt=True, timeout=6)
            rows = [r.rstrip() for r in screen.splitlines()[:24] if r.strip()]
            args = line.lstrip().partition(' ')[2]
            assert rows[rows.index(echo)+1:-1] == ([' ' + args.upper()] if args else []), screen

    with tempfile.TemporaryDirectory() as tmp:
        run_case(Path(tmp), KERNEL / 'cpm80.sys', (), None, 'A>', cpu='v20',
                 extra={'TAIL.COM': tail}, after=verify)
    print('PASS command tail preserves argument spacing', flush=True)


def check_profile():
    """PROFILE.SUB runs once from the CCP on a cold boot, never on a warm boot."""
    submit = (ROOT / 'commands/submit/submit.com').read_bytes()
    hello = b'PROFILE RAN\r\n\x1a'
    # SUBMIT PROFILE.SUB output: the typed line, then the file it prints.
    profile = b'type hello.txt\r\n\x1a'
    # A $$$.sub left on the boot disk takes precedence: one record, last line.
    seeded = bytes([14]) + b'type seed.txt\0'
    seeded = seeded.ljust(128, b'\0')
    base = {'SUBMIT.COM': submit, 'HELLO.TXT': hello, 'SEED.TXT': b'SEEDED\r\n\x1a'}

    def warm(console, screen):
        assert screen.count('PROFILE RAN') == 1, screen
        console.wait('A>', prompt=True, timeout=5)
        console.send('key +Ctrl c -Ctrl')
        console.command('dir hello.txt')
        screen = console.wait('HELLO    TXT', prompt=True, timeout=5)
        assert screen.count('PROFILE RAN') == 1 and screen.count('TYPE HELLO') == 1, screen

    def absent(console, screen):
        assert 'SUBMIT' not in screen and 'PROFILE RAN' not in screen, screen

    def seed(console, screen):
        console.wait('A>', prompt=True, timeout=5)
        screen = console.wait('SEEDED', prompt=True, timeout=5)
        assert 'PROFILE RAN' not in screen and 'SUBMIT' not in screen, screen

    for label, extra, expected, after in (
            ('PROFILE.SUB runs on cold boot only', {**base, 'PROFILE.SUB': profile}, 'PROFILE RAN', warm),
            ('unrelated dollar file allows PROFILE.SUB',
             {**base, 'PROFILE.SUB': profile, '$TEMP.TXT': hello}, 'PROFILE RAN', warm),
            ('no PROFILE.SUB', base, 'A>', absent),
            ('$$$.sub has priority over PROFILE.SUB', {**base, 'PROFILE.SUB': profile, '$$$.SUB': seeded},
             'SEEDED', seed)):
        with tempfile.TemporaryDirectory() as folder:
            run_case(Path(folder), KERNEL / 'cpm80.sys', (), None, expected, cpu='upd9002',
                     timeout=5, extra=extra, after=after)
        print(f'PASS {label}', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--media', action='store_true')
    mode.add_argument('--dform', action='store_true')
    mode.add_argument('--hard', type=Path, metavar='IMAGE')
    parser.add_argument('--cpm86', type=Path, metavar='SYS', help='override the bundled CP/M-86 system image')
    parser.add_argument('--pip86', type=Path, metavar='CMD', help='CP/M-86 PIP for disk interchange')
    args = parser.parse_args()
    cpm86 = args.cpm86.resolve() if args.cpm86 else None
    if args.hard and not (cpm86 and args.pip86):
        parser.error('--hard requires --cpm86 and --pip86')
    both = ('CPM80.SYS', 'CPM86.SYS')
    cpm80 = 'CP/M-80 V2.2 U0'
    if args.media:
        for size in (320, 720, 1440):
            with tempfile.TemporaryDirectory() as tmp:
                check_media(Path(tmp), size)
            print(f'PASS {size}K OS boot, VER80, dev directory and cross-drive copy', flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            check_media(Path(tmp), 320, minimum_ram=True)
        print('PASS 80 KiB RAM: sector reads, cross-drive copy and BASIC launch', flush=True)
        return
    if args.hard:
        original = args.hard.read_bytes()
        mbr = original[:512]
        entry = next(mbr[i:i+16] for i in range(446, 510, 16) if mbr[i+4] == 0xdb)
        heads, sectors = entry[5]+1, entry[6]&63
        cylinder = (entry[2]&192)*4 + entry[3]
        offset = (cylinder*heads*sectors+3)*512
        label = original[offset:offset+512]
        assert (heads, sectors) == tuple(label[37:39]), 'fixture requires cylinder-aligned end'
        geometry = (len(original)//(heads*sectors*512), heads, sectors)
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / 'hard.img').write_bytes(original)
            for phase in ('seed', 'copy', 'readback'):
                direct = KERNEL / 'cpm80.sys' if phase == 'copy' else cpm86
                run_case(d, direct, (), None, cpm80 if phase == 'copy' else 'A>',
                         hd_stage=phase, hd_geometry=geometry, cpm86=cpm86, pip86=args.pip86.resolve())
                print(f'PASS hard disk {phase}', flush=True)
            result = (d / 'hard.img').read_bytes()
            data_start = (cylinder+1)*heads*sectors*512
            end = 512*(int.from_bytes(entry[8:12], 'little')+int.from_bytes(entry[12:16], 'little'))
            assert result[:data_start] == original[:data_start] and result[end:] == original[end:]
            # Clear block zero's reservation on a disposable disk, retaining
            # a valid label checksum. Mount must reject it before any write.
            invalid = bytearray(original)
            assert invalid[offset+50] & 0x80
            invalid[offset+50] &= 0x7f
            checksum = int.from_bytes(invalid[offset+510:offset+512], 'little')
            invalid[offset+510:offset+512] = ((checksum + 128) & 0xffff).to_bytes(2, 'little')
            (d / 'hard.img').write_bytes(invalid)
            run_case(d, KERNEL / 'cpm80.sys', (), None, cpm80, hd_stage='reject', hd_geometry=geometry)
            assert (d / 'hard.img').read_bytes() == invalid
            print('PASS hard disk rejects an unreserved directory block', flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            if check_large(Path(tmp), original, cpm86, args.pip86.resolve()):
                print('PASS large volume: HD boot, CP/M-80 copy above 8 MiB, CP/M-86 readback', flush=True)
            else:
                print('SKIP large volume: the image is 8 MiB or smaller', flush=True)
        return
    if args.dform:
        for size in (320, 720, 1440):
            with tempfile.TemporaryDirectory() as folder:
                run_case(Path(folder), KERNEL / 'cpm80.sys', (), None, cpm80, format_floppy=size)
            print(f'PASS DFORM {size}K: drive checks, cancellation, full format and byte comparison', flush=True)
        return
    check_list_echo()
    check_relogin()
    check_disk_errors()
    check_build_outputs()
    check_command_tail()
    check_batch_owner()
    check_profile()
    # Truncate inside the final allocation block: counting whole blocks
    # would incorrectly let this through despite the missing file record.
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        short = d / 'short.sys'
        short.write_bytes((KERNEL / 'cpm80.sys').read_bytes()[:-128])
        run_case(d, None, both[:1], None, 'Invalid system image', system80=short)
        print('PASS selector rejects truncated code group', flush=True)
    # One missing record inside an allocated block, a missing extent,
    # and a short DATA group after a complete CODE group.
    for name, image, size in (('record', KERNEL / 'cpm80.sys', -128),
                              ('extent', REF / 'cpm.sys', 16384),
                              ('DATA', REF / 'ccpm.sys', -128)):
        with tempfile.TemporaryDirectory() as folder:
            short = Path(folder) / 'short.sys'
            short.write_bytes(image.read_bytes()[:size])
            run_case(Path(folder), short, (), None, 'Error while reading System File',
                     boot_name='CCPM.SYS' if name == 'DATA' else 'CPM.SYS')
        print(f'PASS standalone loader rejects missing {name}', flush=True)
    with tempfile.TemporaryDirectory() as folder:
        run_case(Path(folder), KERNEL / 'cpm80.sys', (), None,
                 'Press a key to reboot.', cpu='8088', timeout=5)
    print('PASS direct CP/M-80 rejects a non V20/V30 CPU', flush=True)
    with tempfile.TemporaryDirectory() as folder:
        run_case(Path(folder), REF / 'ccpm.sys', (), None, 'Console=0', boot_name='CCPM.SYS')
    print('PASS direct CCP/M-86', flush=True)
    cp86 = cpm86 or REF / 'cpm.sys'
    cp_prompt = 'A>' if cpm86 else 'Memory (Kb)'
    concurrent = ('CPM80.SYS', 'CCPM86.SYS')
    cases = [('direct CP/M-80', KERNEL / 'cpm80.sys', (), None, cpm80),
             ('direct CP/M-86', cp86, (), None, cp_prompt),
             ('only CP/M-86', None, both[1:], None, cp_prompt),
             ('only CP/M-80', None, both[:1], None, cpm80),
             ('select CP/M-86', None, both, '2', cp_prompt),
             ('timeout CP/M-86', None, both, 'timeout', cp_prompt),
             ('select CP/M-80', None, both, '1', cpm80),
             ('neither file', None, (), None, 'Press a key to reboot.'),
             ('only CCPM86.SYS', None, concurrent[1:], None, 'Console=0'),
             ('CCPM86.SYS before CPM86.SYS', None, ('CPM86.SYS', 'CCPM86.SYS'), None, 'Console=0'),
             ('select CCP/M-86', None, concurrent, '2', 'Console=0'),
             ('timeout CCP/M-86', None, concurrent, 'timeout', 'Console=0'),
             ('select CP/M-80 with CCP/M-86', None, concurrent, '1', cpm80)]
    for label, direct, names, key, expected in cases:
        with tempfile.TemporaryDirectory() as folder:
            run_case(Path(folder), direct, names, key, expected, cpm86=cp86,
                     timeout=5 if label == 'neither file' else 20)
        print(f'PASS {label}', flush=True)


if __name__ == '__main__':
    main()
