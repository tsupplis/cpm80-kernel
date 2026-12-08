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
    shutil.copyfile(ROOT / 'commands/runz80/test/z80args.asm', folder / 'z80args.asm')
    run('tnylpo', '-n', ROOT / 'commands/asm80/asm80.com', 'z80args')
    run('pcdev_hexcom', 'z80args')
    run('cpmcp', '-f', 'cpm86-320', 'logical', 'z80args.com', '0:test.zpm')
    ver80 = ROOT / 'commands/ver80/ver80.com'
    # CP/M 2.2 copies whole records. Give the source a known final record
    # so a byte comparison includes padding as well as executable bytes.
    data = ver80.read_bytes()
    (folder / 'test.com').write_bytes(data + b'\xa5' * (-len(data) % 128))
    run('cpmcp', '-f', 'cpm86-320', 'logical', 'test.com', '0:test.com')
    if foreign:
        run('cpmrm', '-f', 'cpm86-320', 'logical', '0:cpm.sys')
        run('cpmcp', '-f', 'cpm86-320', 'logical', foreign, '0:cpm.sys')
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
