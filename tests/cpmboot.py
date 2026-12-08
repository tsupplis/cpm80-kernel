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
            keyname = {' ': 'Space', '.': 'Period', ':': '+Shift Semicolon -Shift', '=': 'Equal'}.get(char, char)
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
             hd_geometry=None, cpm86=None, pip86=None, system80=None):
    def run(*args):
        subprocess.run(args, cwd=folder, check=True, stdout=subprocess.PIPE)

    (folder / 'diskdefs').write_bytes((ROOT / 'media/diskdefs').read_bytes())
    run(sys.executable, ROOT / 'tools/pack_floppy_320.py', 'logical.img', '--boot', KERNEL / 'boot.bin',
        '--loader', KERNEL / 'loader.bin', '--format', 'cpm86-320')
    files = {'CPM.SYS': direct or KERNEL / 'cpmboot.sys',
             'CPM80.SYS': system80 or KERNEL / 'cpm80.sys', 'CPM86.SYS': cpm86}
    for name in ('CPM.SYS', *names):
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', files[name], '0:' + name)
    # Run an 8080 transient through BDOS, then jump to zero for a warm boot.
    # SAVE will write these exact two records back from the transient area.
    direct80 = direct == KERNEL / 'cpm80.sys'
    if direct80:
        code = bytes.fromhex('11 0b 01 0e 09 cd 05 00 c3 00 00')
        probe = (code + b'WARM BOOT TEST$').ljust(256, b'.')
        (folder / 'probe.com').write_bytes(probe)
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', 'probe.com', '0:PROBE.COM')
        shutil.copyfile(ROOT / 'tests/edit80.asm', folder / 'edit80.asm')
        run('tnylpo', '-n', ROOT / 'dev/mac80.com', 'edit80')
        run('pcdev_hexcom', 'edit80')
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', 'edit80.com', '0:EDIT80.COM')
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
    run(sys.executable, ROOT / 'tools/pack_floppy_order.py', 'twist', 'logical.img', 'boot.img')
    cfg = (ROOT / 'media/cpm80.cfg').read_text()
    attach_roms(folder)
    if format_floppy:
        cfg += '\ndisk { drive=1 type="auto" file="target.psi" }\n'
    if hd_stage:
        cyl, heads, sectors = hd_geometry
        cfg = re.sub(r'floppy_disk_drives\s*=\s*\d+', 'floppy_disk_drives = 2', cfg)
        cfg += f'\ndisk {{ drive=128 type="image" file="hard.img" c={cyl} h={heads} s={sectors} }}\n'
    (folder / 'test.cfg').write_text(cfg + '\ndisk { drive=0 type="auto" file="boot.img" }\n')
    with guest(folder) as console:
        wait, send, command = console.wait, console.send, console.command
        if key:
            wait('Select 1 or 2')
            send('key ' + key)
        screen = wait(expected)
        if not key:
            assert 'Select 1 or 2' not in screen, screen
        if expected == 'CP/M-80 V2.2 U0':
            screen = wait('A>', prompt=True)
            rows = [row.rstrip() for row in screen.splitlines()[:24]]
            load = 'Loading CPM.SYS' if direct80 else 'Loading CPM80.SYS'
            loader_row = next((i for i, row in enumerate(rows) if row.startswith(load)), None)
            assert loader_row is not None, screen
            banner = 'CP/M-80 for the IBM PC and IBM PC XT  Version 2.2'
            signon = rows.index(banner)
            assert signon > loader_row and rows[signon-1] == '', screen
            assert rows[signon+1:signon+4] == ['Copyright (C) 1976-1980, Digital Research', '', 'A>'], screen
            assert 'Hardware Supported' not in screen, screen
            frame = (folder / 'screen.bin').read_bytes()
            title = (' ' + expected).encode('ascii')
            assert frame[3840:3840+len(title)*2:2] == title, 'status text'
            assert frame[3841:3841+len(title)*2:2] == bytes([14])*len(title), 'status colour'
            command('dir')
            wait('CPM      SYS', prompt=True)
        if direct80:
            # Fill the CCP buffer without Return. An extra key must be
            # ignored, and deletion must free exactly one character.
            for keyname in ['x'] * 125 + ['y', 'z', 'q', 'Backspace', 'b']:
                send('key ' + keyname + '\nc 20000')
            wait('xxxyb', at_cursor=True)
            send('key +Ctrl u -Ctrl\nc 20000')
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
        boot = (KERNEL / 'boot.bin').read_bytes()
        loader = (KERNEL / 'loader.bin').read_bytes()
        track[:len(boot)] = boot
        if format_floppy == 320:
            track[511] = 1
        else:
            track[510:512] = bytes([1, format_floppy // 10])
        track[0x900:0x900+len(loader)] = loader
        assert data == track + bytes([0xe5]) * (format_floppy*1024-4096), 'Formatted disk differs'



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
        console.wait('TPA Size (58.7K)', prompt=True)
        console.send('key Up')
        console.wait('A>ver80', at_cursor=True)
        console.send('key Return')
        screen = console.wait('TPA Size (58.7K)', prompt=True)
        rows = [row.rstrip() for row in screen.splitlines()]
        start = rows.index('CP/M BDOS Version (2.2)')
        assert rows[start:start+5] == [
            'CP/M BDOS Version (2.2)', 'Machine (8080)',
            'BDOS Address (0xEC00)', 'BIOS Address (0xFA00)', 'TPA Size (58.7K)',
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--media', action='store_true')
    mode.add_argument('--dform', action='store_true')
    mode.add_argument('--hard', type=Path, metavar='IMAGE')
    parser.add_argument('--cpm86', type=Path, metavar='SYS', help='include CP/M-86 boot cases')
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
        return
    if args.dform:
        for size in (320, 720, 1440):
            with tempfile.TemporaryDirectory() as folder:
                run_case(Path(folder), KERNEL / 'cpm80.sys', (), None, cpm80, format_floppy=size)
            print(f'PASS DFORM {size}K: drive checks, cancellation, full format and byte comparison', flush=True)
        return
    # Truncate inside the final allocation block: counting whole blocks
    # would incorrectly let this through despite the missing file record.
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        short = d / 'short.sys'
        short.write_bytes((KERNEL / 'cpm80.sys').read_bytes()[:-128])
        run_case(d, None, both[:1], None, 'Invalid system image', system80=short)
        print('PASS selector rejects truncated code group', flush=True)
    cases = [('direct CP/M-80', KERNEL / 'cpm80.sys', (), None, cpm80),
             ('direct CP/M-86', cpm86, (), None, 'A>'),
             ('only CP/M-86', None, both[1:], None, 'A>'),
             ('only CP/M-80', None, both[:1], None, cpm80),
             ('select CP/M-86', None, both, '2', 'A>'),
             ('select CP/M-80', None, both, '1', cpm80),
             ('neither file', None, (), None, 'Missing CPM80.SYS and CPM86.SYS')]
    for label, direct, names, key, expected in cases:
        if not cpm86 and (label == 'direct CP/M-86' or 'CPM86.SYS' in names):
            continue
        with tempfile.TemporaryDirectory() as folder:
            run_case(Path(folder), direct, names, key, expected, cpm86=cpm86)
        print(f'PASS {label}', flush=True)


if __name__ == '__main__':
    main()
