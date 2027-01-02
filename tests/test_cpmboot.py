"""Boot private V20 images and supply the shared PCE console and disk fixtures."""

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
KERNEL = Path(os.environ.get('TEST_KERNEL', ROOT / 'kernel'))
COMMANDS = Path(os.environ.get('TEST_COMMANDS', ROOT / 'commands'))
DFORM = COMMANDS / 'dform'
REF = ROOT / 'tests/ref'
PRIVATE = Path(os.environ.get('TEST_DISKS', KERNEL / 'tests/work'))
WORK = ROOT / 'tests/work'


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
        proc = subprocess.Popen([os.environ.get('PCE', 'pce-ibmpc'), '-c', 'test.cfg', '-t', 'null', '-g', 'vga'],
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
        subprocess.run(args, cwd=folder, check=True, stdout=subprocess.PIPE, timeout=30)

    (folder / 'diskdefs').write_bytes((ROOT / 'media/diskdefs').read_bytes())
    # Normal boots use the kernel's own disk. Selector and malformed-image
    # cases require a fresh directory, or even a different boot filename.
    native = direct == KERNEL / 'cpm80.sys' and boot_name == 'CPM.SYS'
    if native:
        run(sys.executable, ROOT / 'tools/pack_floppy_order.py', 'untwist',
            PRIVATE / 'os.img', 'logical.img')
    else:
        shutil.copyfile(PRIVATE / 'blank.raw', folder / 'logical.img')
    files = {boot_name: direct or KERNEL / 'cpmboot.sys',
             'CPM80.SYS': system80 or KERNEL / 'cpm80.sys',
             'CPM86.SYS': cpm86 or REF / 'cpm.sys',
             'CCPM86.SYS': REF / 'ccpm.sys'}
    for name in (names if native else (boot_name, *names)):
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', files[name], '0:' + name)
    for name, data in (extra or {}).items():
        (folder / 'extra.bin').write_bytes(data)
        dest = name if ':' in name else '0:' + name
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', 'extra.bin', dest)
    # Run an 8080 transient through BDOS, then jump to zero for a warm boot.
    # SAVE will write these exact two records back from the transient area.
    direct80 = native and not cpu
    probes = direct80 and not format_floppy
    if probes:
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
            run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', WORK / (name + '.com'), '0:' + name + '.COM')
        # The guest builds VIDEO.COM from this HEX. Make builds the reference independently.
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', WORK / 'video.hex', '0:VIDEO.HEX')
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img',
            COMMANDS / 'hexcom/hexcom.com', '0:HEXCOM.COM')
    if hd_stage:
        pip = COMMANDS / 'pip/pip.com' if direct80 else pip86
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', pip, '0:' + pip.name.upper())
        (folder / 'sample.txt').write_bytes(b'DR VOLUME INTERCHANGE OK\r\n\x1a')
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', 'sample.txt', '0:SAMPLE.TXT')
    if format_floppy:
        run('psi', '-n', str(format_floppy), '-F', '165', '-o', 'target.psi')
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img',
            COMMANDS / 'dform/dform.com', '0:DFORM.COM')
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
    cfg = (PRIVATE / 'pce.cfg').read_text()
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
        if probes:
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
            # A repaint or a move of several cells happens with the cursor
            # off, and Backspace at the end costs a few ROM video calls.
            def video(tail, *keys):
                """Press keys; return (ROM video calls, those made with the cursor showing)."""
                log = folder / 'pce.log'
                start = log.stat().st_size
                for name in keys:
                    send('key ' + name + '\nc 20000')
                wait(tail, at_cursor=True, timeout=6)
                calls = exposed = 0
                showing = True
                for ah, cx in re.findall(r'int 10 \[AX=([0-9A-F]{2})[0-9A-F]{2} BX=[0-9A-F]{4} CX=([0-9A-F]{4})',
                                         log.read_bytes()[start:].decode('latin1')):
                    if ah == '01':
                        showing = not int(cx, 16) & 0x2000
                    elif ah in ('02', '09', '0A', '0E'):
                        calls += 1
                        exposed += showing
                assert showing, ('cursor left off', keys)
                return calls, exposed
            # A key rewrites only the cells from the first byte it changes,
            # and a move to the right replays only the cells it crosses. Mark
            # the cells of the line on the screen, press the key, and read
            # back which marks the editor replaced, and with what.
            mark = 0xB1
            text = ';abcdefgh'
            for keyname in ['Semicolon'] + list(text[1:]):
                send('key ' + keyname + '\nc 20000')
            rows = wait(text, at_cursor=True).splitlines()[:24]
            row = max(index for index, shown in enumerate(rows) if shown.strip())
            start = row * 80 + len(rows[row].rstrip()) - len(text)
            for case, before, marked, keyname, kept, written in (
                    ('append', [], 9, 'i', 9, 'i'),
                    ('Backspace at end', [], 10, 'Backspace', 9, ' '),
                    ('Home', [], 9, 'Home', 9, ''),
                    ('Right', [], 9, 'Right', 0, ';'),
                    ('insert after the first byte', [], 9, 'x', 1, 'xabcdefgh'),
                    ('End', [], 10, 'End', 2, 'abcdefgh'),
                    ('Left', [], 10, 'Left', 10, ''),
                    ('insert in the middle', ['Left', 'Left'], 10, 'y', 7, 'yfgh'),
                    ('Delete in the middle', [], 11, 'Delete', 8, 'gh ')):
                for moved in before:
                    send('key ' + moved + '\nc 20000')
                for cell in range(start, start + marked):
                    send(f'e b800:{2 * cell:x} {mark:x}')
                send('key ' + keyname + '\nc 20000')
                wait('')
                wanted = (bytes([mark]) * kept + written.encode()).ljust(marked, bytes([mark]))
                shown = (folder / 'screen.bin').read_bytes()[2 * start:2 * (start + len(wanted)):2]
                assert shown == wanted, (case, shown, wanted)
            send('key +Ctrl u -Ctrl\nc 20000')
            for keyname in ['a'] * 95 + list('bcdef'):
                send('key ' + keyname + '\nc 20000')
            wait('bcdef', at_cursor=True)
            send('log int 10 ax')
            for case, keys, tail in (('Home', ['Home'], 'bcdef'), ('insert', ['z'], 'bcdef'),
                                     ('Backspace', ['Backspace'], 'bcdef'), ('End', ['End'], 'bcdef')):
                calls, exposed = video(tail, *keys)
                assert exposed <= 2, (case, calls, exposed)
            calls, exposed = video('bcde', 'Backspace')
            assert calls <= 8, ('Backspace at end', calls, exposed)
            # From the first row of this two-row command Ctrl-C first goes to
            # the end: the text stays whole, ^C follows it and the warm start
            # prompts below it.
            send('key Home\nc 20000')
            send('key +Ctrl c -Ctrl\nc 20000')
            typed = 'a' * 95 + 'bcde'
            rows = [row.rstrip() for row in wait('A>', at_cursor=True, timeout=8).splitlines()[:24] if row.strip()]
            # Ctrl-U above left the line on a row indented to the prompt width.
            assert rows[-3:] == ['  ' + typed[:78], typed[78:] + '^C', 'A>'], rows[-4:]
            # Ctrl-U and Ctrl-R leave the line the same way: '#' follows the
            # whole text and the new row starts below it. Ctrl-R keeps the cursor.
            for keyname in ['b'] * 100 + ['Home', '+Ctrl u -Ctrl', 'u']:
                send('key ' + keyname + '\nc 20000')
            rows = [row.rstrip() for row in wait('  u', at_cursor=True, timeout=8).splitlines()[:24] if row.strip()]
            assert rows[-3:] == ['A>' + 'b' * 78, 'b' * 22 + '#', '  u'], rows[-4:]
            for keyname in ['Backspace'] + ['c'] * 100 + ['Home', '+Ctrl r -Ctrl', 'x']:
                send('key ' + keyname + '\nc 20000')
            rows = [row.rstrip() for row in wait('c' * 23, at_cursor=True, timeout=8).splitlines()[:24] if row.strip()]
            assert rows[-4:] == ['  ' + 'c' * 78, 'c' * 22 + '#', '  x' + 'c' * 77, 'c' * 23], rows[-5:]
            # Ctrl-E continues below the whole text, from the first column.
            for keyname in ['+Ctrl u -Ctrl'] + ['d'] * 100 + ['Home', '+Ctrl e -Ctrl', 'x']:
                send('key ' + keyname + '\nc 20000')
            rows = [row.rstrip() for row in wait('d' * 21, at_cursor=True, timeout=8).splitlines()[:24] if row.strip()]
            assert rows[-4:] == ['  ' + 'd' * 78, 'd' * 22, 'x' + 'd' * 79, 'd' * 21], rows[-5:]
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
    if probes:
        run(sys.executable, ROOT / 'tools/pack_floppy_order.py', 'untwist', 'boot.img', 'result.img')
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'result.img', '0:COPY.COM', 'copy.com')
        assert (folder / 'copy.com').read_bytes() == probe, 'SAVE payload differs'
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'result.img', '0:VIDEO.COM', 'guest.com')
        program = (WORK / 'video.com').read_bytes()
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
             'CPM86.SYS': cpm86.read_bytes(), 'PIP.COM': (COMMANDS / 'pip/pip.com').read_bytes(),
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
    cfg = (PRIVATE / 'pce.cfg').read_text()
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
        # echoes its backspace as back, erase, back. Direct LIST sends only to LPT1.
        assert (c.folder / 'printer.txt').read_bytes() == b'abcab\b \bc!'

    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        run_case(d, KERNEL / 'cpm80.sys', (), None, 'A>', cpu='v20',
                 extra={'ECHO80.COM': (WORK / 'echo80.com').read_bytes()}, after=exercise)
    print('PASS Ctrl-P fallback, enhanced editing and direct LIST', flush=True)


def check_relogin():
    """The replacement adds a file that owns a previously free block."""
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)

        def run(*args):
            subprocess.run(args, cwd=d, check=True, timeout=15, stdout=subprocess.PIPE)

        extra = {'RELOGIN.COM': (WORK / 'relogin.com').read_bytes()}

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


def check_directory():
    """Exercise ordered wildcard results and all six public disk vectors."""
    def search(c, screen):
        c.command('dirtest')
        screen = c.wait('DIRTEST ', prompt=True, timeout=6)
        assert 'DIRTEST 111111' in screen, f'SETTRK SETSEC SETDMA READ WRITE SECTRAN\n{screen}'

    extra = {'DIRTEST.COM': (WORK / 'dirtest.com').read_bytes()}
    for n in range(6):
        extra[f'SCAN{n}.BIN'] = bytes([n]) * 128
    with tempfile.TemporaryDirectory() as tmp:
        run_case(Path(tmp), KERNEL / 'cpm80.sys', (), None, 'A>', cpu='v20',
                 extra=extra, attributed=(b'SCAN3   BIN',), after=search)
    print('PASS ordered wildcard search, attributes and six BIOS disk vectors', flush=True)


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
    extra = {'ASM80.COM': (COMMANDS / 'asm80/asm80.com').read_bytes(),
             'HEXCOM.COM': (COMMANDS / 'hexcom/hexcom.com').read_bytes(),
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


def check_floppy_copy():
    """Copy one sector and count its BIOS transfers separately from directory updates."""
    def copy(c, screen):
        c.send('log int 13 1')
        c.command('pip dest.dat=source.dat')
        screen = c.wait('A>pip dest.dat=source.dat', prompt=True)
        assert 'ERROR' not in screen, screen

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        data = b''.join(bytes([n]) * 128 for n in b'ABCD')
        extra = {'PIP.COM': (COMMANDS / 'pip/pip.com').read_bytes(), 'SOURCE.DAT': data}
        run_case(folder, KERNEL / 'cpm80.sys', (), None, 'A>', cpu='v20', extra=extra, after=copy)
        trace = (folder / 'pce.log').read_text(errors='replace')
        # On the 320 KiB test disk cylinder 1 holds the directory. All four
        # data writes must address the same sector after just one read.
        ops = re.findall(r'int 13 \[AX=(0[23]01) BX=\w+ CX=(\w{4}) DX=(\w{2})00 ', trace)
        writes = [(cx, head) for op, cx, head in ops if op == '0301' and (cx[:2], head) != ('01', '00')]
        assert len(writes) == 4 and len(set(writes)) == 1, f'A: data writes {writes}'
        sector = [op for op, cx, head in ops if (cx, head) == writes[0]]
        assert sector == ['0201'] + ['0301'] * 4, f'A: sector I/O {sector}'
        subprocess.run([sys.executable, ROOT / 'tools/pack_floppy_order.py', 'untwist',
                        'boot.img', 'after.img'], cwd=folder, check=True, timeout=10)
        subprocess.run(['cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'after.img', '0:dest.dat',
                        'result'], cwd=folder, check=True, timeout=10)
        assert (folder / 'result').read_bytes() == data, 'A: copied sector contents'
    print('PASS floppy sector reuse and synchronous writes', flush=True)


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
    submit = (COMMANDS / 'submit/submit.com').read_bytes()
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


CASES = {
    'echo': check_list_echo,
    'relogin': check_relogin,
    'directory': check_directory,
    'errors': check_disk_errors,
    'copy': check_floppy_copy,
    'build': check_build_outputs,
    'tail': check_command_tail,
    'batch': check_batch_owner,
    'profile': check_profile,
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--case', choices=CASES)
    mode.add_argument('--boot', metavar='CASE', help='one boot scenario from the test Makefile')
    mode.add_argument('--dform', type=int, choices=(320, 720, 1440))
    mode.add_argument('--hard', type=Path, metavar='IMAGE')
    parser.add_argument('--cpm86', type=Path, metavar='SYS', help='override the bundled CP/M-86 system image')
    parser.add_argument('--pip86', type=Path, metavar='CMD', help='CP/M-86 PIP for disk interchange')
    args = parser.parse_args()
    cpm86 = args.cpm86.resolve() if args.cpm86 else None
    if args.hard and not (cpm86 and args.pip86):
        parser.error('--hard requires --cpm86 and --pip86')
    both = ('CPM80.SYS', 'CPM86.SYS')
    cpm80 = 'CP/M-80 V2.2 U0'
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
        with tempfile.TemporaryDirectory() as folder:
            run_case(Path(folder), KERNEL / 'cpm80.sys', (), None, cpm80, format_floppy=args.dform)
        print(f'PASS DFORM {args.dform}K: drive checks, cancellation, full format and byte comparison', flush=True)
        return
    if args.case:
        CASES[args.case]()
        return
    # The Makefile selects one boot per process. A short file may still own
    # the complete last allocation block, so remove records, not blocks.
    case = args.boot
    cp86 = cpm86 or REF / 'cpm.sys'
    cp_prompt = 'A>' if cpm86 else 'Memory (Kb)'
    concurrent = ('CPM80.SYS', 'CCPM86.SYS')
    # Direct system (None for the selector), installed files, key, expected text.
    boots = {
        'direct80': (KERNEL / 'cpm80.sys', (), None, cpm80),
        'direct86': (cp86, (), None, cp_prompt),
        'only86': (None, both[1:], None, cp_prompt),
        'only80': (None, both[:1], None, cpm80),
        'select86': (None, both, '2', cp_prompt),
        'timeout86': (None, both, 'timeout', cp_prompt),
        'select80': (None, both, '1', cpm80),
        'empty': (None, (), None, 'Press a key to reboot.'),
        'onlyccpm': (None, concurrent[1:], None, 'Console=0'),
        'priority': (None, ('CPM86.SYS', 'CCPM86.SYS'), None, 'Console=0'),
        'selectccpm': (None, concurrent, '2', 'Console=0'),
        'timeoutccpm': (None, concurrent, 'timeout', 'Console=0'),
        'select80ccpm': (None, concurrent, '1', cpm80),
    }
    truncated = {
        'record': (KERNEL / 'cpm80.sys', -128),
        'extent': (REF / 'cpm.sys', 16384),
        'data': (REF / 'ccpm.sys', -128),
    }
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        short = folder / 'short.sys'
        if case == 'code':
            short.write_bytes((KERNEL / 'cpm80.sys').read_bytes()[:-128])
            run_case(folder, None, both[:1], None, 'Invalid system image', system80=short)
        elif case in truncated:
            image, limit = truncated[case]
            short.write_bytes(image.read_bytes()[:limit])
            run_case(folder, short, (), None, 'Error while reading System File',
                     boot_name='CCPM.SYS' if case == 'data' else 'CPM.SYS')
        elif case == '8088':
            run_case(folder, KERNEL / 'cpm80.sys', (), None,
                     'Press a key to reboot.', cpu='8088', timeout=5)
        elif case == 'directccpm':
            run_case(folder, REF / 'ccpm.sys', (), None, 'Console=0', boot_name='CCPM.SYS')
        elif case in boots:
            run_case(folder, *boots[case], cpm86=cp86, timeout=5 if case == 'empty' else 20)
        else:
            parser.error(f'unknown boot scenario: {case}')
    print(f'PASS boot {case}', flush=True)


if __name__ == '__main__':
    main()
