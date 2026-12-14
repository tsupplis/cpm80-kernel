"""Boot the distributed launcher with disposable media and Z80-only fixtures."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'tests'))
from cpmboot import ROOT, attach_roms, guest


def check(folder, ram, foreign):
    def run(*args):
        subprocess.run(args, cwd=folder, check=True, stdout=subprocess.PIPE)
    shutil.copyfile(ROOT / 'media/diskdefs', folder / 'diskdefs')
    attach_roms(folder)
    twist = ROOT / 'tools/pack_floppy_order.py'
    run('python3', twist, 'untwist', ROOT / 'media/cpm80-320.img', 'logical')
    run('cpmcp', '-f', 'cpm86-320', 'logical', '0:runz80.com', 'packed.com')
    launcher = (ROOT / 'commands/runz80/runz80.com').read_bytes()
    packed = (folder / 'packed.com').read_bytes()
    assert packed.startswith(launcher) and len(packed) - len(launcher) < 128, 'Rebuild images'
    for name, target in [('z80args', 'test.zpm'), ('z80fcb', 'names.com')]:
        source = Path(__file__).with_name(name + '.asm')
        shutil.copyfile(source, folder / source.name)
        run('tnylpo', '-n', ROOT / 'commands/asm80/asm80.com', name)
        run('pcdev_hexcom', name)
        run('cpmcp', '-f', 'cpm86-320', 'logical', name + '.com', '0:' + target)
    ver80 = ROOT / 'commands/ver80/ver80.com'
    # CP/M 2.2 copies whole records. Give the source a known final record
    # so a byte comparison includes padding as well as executable bytes.
    data = ver80.read_bytes()
    (folder / 'test.com').write_bytes(data + b'\xa5' * (-len(data) % 128))
    run('cpmcp', '-f', 'cpm86-320', 'logical', 'test.com', '0:test.com')
    if foreign:
        run('cpmrm', '-f', 'cpm86-320', 'logical', '0:cpm.sys')
        run('cpmcp', '-f', 'cpm86-320', 'logical', foreign, '0:cpm.sys')
    elif ram >= 84:
        # 0100h..E0FFh. Jump to the last record to prove it was loaded.
        # At E080h print the message at E08Bh with BDOS 9 and warm boot.
        image = bytearray(56 * 1024)
        image[:3] = bytes.fromhex('c3 80 e0')
        last = bytes.fromhex('11 8b e0 0e 09 cd 05 00 c3 00 00') + b'LIMIT OK$'
        image[-128:] = last.ljust(128, b'\x00')
        for name, extra in [('limit.com', 0), ('large.com', 128)]:
            (folder / name).write_bytes(image + bytes(extra))
            run('cpmcp', '-f', 'cpm86-320', 'logical', name, '0:' + name)
        (folder / 'empty.com').touch()
        run('cpmcp', '-f', 'cpm86-320', 'logical', 'empty.com', '0:empty.com')
    run('python3', twist, 'twist', 'logical', 'os.img')
    cfg, count = re.subn(r'(ram\s*\{[^}]*\bsize\s*=\s*)\d+K',
                         rf'\g<1>{ram}K', (ROOT / 'media/cpm80.cfg').read_text())
    assert count == 1
    (folder / 'test.cfg').write_text(cfg + '\ndisk { drive=0 type="auto" file="os.img" }\n')
    with guest(folder) as con:
        con.wait('A>', prompt=True, timeout=60)
        def command(cmd, marker):
            con.command(cmd)
            con.wait(marker, prompt=True)
        if foreign:
            command('runz80 test', 'RUNZ80 requires CP/M-80 for NEC V20 with Z80 support.')
        elif ram < 84:
            command('runz80 test', 'RUNZ80 requires 84 KiB RAM.')
        else:
            for cmd in ('runz80 runz80.com', 'runz80 runz80.com missing'):
                con.command(cmd)
                screen = con.wait(cmd, prompt=True)
                lines = [row.strip() for row in screen.splitlines()[:24] if row.strip()]
                assert lines[-3:] == ['A>' + cmd, 'RUNZ80 cannot be nested.', 'A>'], screen
            command('runz80 a:test a:one.txt b:two.bin', 'Z80 base page OK')
            command('runz80 test.com', 'Machine (Z80)')
            command('runz80 pip proof.com=test.com', 'A>runz80 pip proof.com=test.com')
            command('proof', 'Machine (8080)')
            command('runz80 missing', 'RUNZ80: program not found.')
            # Check only the current command's output, including the return
            # to the CCP. An old LIMIT OK higher on screen must not count.
            failures = []

            def expect(cmd, expected):
                con.command(cmd)
                screen = con.wait('A>' + cmd, prompt=True)
                rows = [s.rstrip() for s in screen.splitlines()[:24] if s.strip()]
                if rows[-3:] != ['A>' + cmd, expected, 'A>']:
                    failures.append((cmd, expected, rows[-3:]))

            for args, fields in [
                ('one=two', 'ONE        |           |'),
                ('abcdefghi.txt two.bin', 'ABCDEFGHTXT|TWO     BIN|'),
                ('one.text two.bin', 'ONE     TEX|TWO     BIN|'),
                ('q:bad.txt two.bin', '           |TWO     BIN|'),
            ]:
                expect('runz80 names ' + args, fields + ' ' + args.upper())
            expect('runz80 test.comx', 'Usage: RUNZ80 [d:]program[.ZPM|.COM] [arguments]')
            expect('runz80 empty', 'RUNZ80: bad load.')
            expect('runz80 limit', 'LIMIT OK')
            expect('runz80 large', 'RUNZ80: bad load.')
            expect('runz80 names one', 'ONE        |           | ONE')
            assert not failures, failures
    if not foreign and ram >= 84:
        run('python3', twist, 'untwist', 'os.img', 'result')
        run('cpmcp', '-f', 'cpm86-320', 'result', '0:proof.com', 'proof.com')
        assert (folder / 'proof.com').read_bytes() == (folder / 'test.com').read_bytes()
    print('PASS RUNZ80', foreign or f'{ram} KiB')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--foreign', type=Path, help='older CP/M-80 or CP/M-816 system image')
    parser.add_argument('--ram', type=int, default=640)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp), args.ram, args.foreign.resolve() if args.foreign else None)
