"""Boot one release pair in PCE. Only disposable copies receive writes."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from test_cpmboot import ROOT, attach_roms, guest


MINIMUM_RAM = 81    # KiB; the kernel refuses to start below it


def check_refusal(folder, size):
    """One KiB below the minimum the kernel must stop before using the bank."""
    shutil.copyfile(ROOT / 'media' / f'cpm80-{size}.img', folder / 'boot.img')
    attach_roms(folder)
    cfg, count = re.subn(r'(ram\s*\{[^}]*\bsize\s*=\s*)\d+K', rf'\g<1>{MINIMUM_RAM - 1}K',
                         (ROOT / 'media/cpm80.cfg').read_text())
    assert count == 1, 'Expected one RAM definition in cpm80.cfg'
    (folder / 'test.cfg').write_text(cfg + '\ndisk { drive=0 type="auto" file="boot.img" }\n')
    with guest(folder) as console:
        console.wait(f'CP/M-80 requires {MINIMUM_RAM}K RAM.')


def check_media(folder, size, minimum_ram=False):
    """Boot the shipped pair using the distributed machine configuration.

    Copy both images before writing. Copy ED from B to A in the guest and
    read it back independently with the source project's cpmtools geometry.
    """
    root = ROOT
    for name in (f'cpm80-{size}.img', f'cpm80-{size}-dev.img'):
        shutil.copyfile(root / 'media' / name, folder / name)
    shutil.copyfile(root / 'media/diskdefs', folder / 'diskdefs')
    attach_roms(folder)
    cfg = (root / 'media/cpm80.cfg').read_text()
    if minimum_ram:
        cfg, count = re.subn(r'(ram\s*\{[^}]*\bsize\s*=\s*)\d+K', rf'\g<1>{MINIMUM_RAM}K', cfg)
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
            # loading BASIC, including the single-sector path at minimum RAM.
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


if __name__ == '__main__':
    size = int(sys.argv[1])
    with tempfile.TemporaryDirectory() as work:
        check_media(Path(work), size, minimum_ram='--minimum' in sys.argv)
    print(f'PASS {size}K release pair, boot, disk access and cross-drive copy')
    if '--minimum' in sys.argv:
        with tempfile.TemporaryDirectory() as work:
            check_refusal(Path(work), size)
        print(f'PASS {size}K boot refused with {MINIMUM_RAM - 1} KiB RAM')
