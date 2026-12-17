"""Build kernel sources, DFORM and HDMAINT with only their declared inputs.

Run after make and make -C kernel check cpmboot.sys. Compare emitted files with the
integrated build so a missing input cannot silently produce a different unit.
"""
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
UNITS = {
    'ccp80.hex': ('ccp.asm', 'map80.lib'),
    'bdos80.hex': ('bdos.asm', 'map80.lib'),
    'v20bios.hex': ('v20bios.asm', 'map80.lib'),
    'cpm80.h86': ('cpm80.a86', 'map80.lib', 'pcio.lib', 'pcdisks.lib'),
    'pcports.h86': ('pcports.a86', 'pcio.lib'),
    'pcwarm.h86': ('pcwarm.a86', 'pcio.lib'),
    'pchdisk.h86': ('pchdisk.a86', 'pcio.lib'),
    'pcvideo.h86': ('pcvideo.a86', 'pcio.lib'),
    'lineedit.h86': ('lineedit.a86', 'pcio.lib'),
    'zcore.h86': ('zcore.a86', 'pcio.lib', 'map80.lib'),
    'cpmboot.sys': ('cpmboot.a86',),
}


def check(target, inputs):
    kernel = ROOT / 'kernel'
    expected = (kernel / target).read_bytes()
    with tempfile.TemporaryDirectory() as work:
        unit = Path(work) / 'kernel'
        unit.mkdir()
        for name in ('Makefile', *inputs):
            shutil.copyfile(kernel / name, unit / name)
        if target.endswith('.hex'):
            dev = unit.parent / 'dev'
            dev.mkdir()
            shutil.copyfile(ROOT / 'dev/mac80.com', dev / 'mac80.com')
        subprocess.run(['make', target], cwd=unit, timeout=30, check=True)
        if not expected or (unit / target).read_bytes() != expected:
            raise AssertionError(f'{target} differs in isolation')
    print(f'PASS isolated {target}', flush=True)


def check_dform():
    source = ROOT / 'commands/dform'
    with tempfile.TemporaryDirectory() as work:
        unit = Path(work) / 'commands/dform'
        unit.mkdir(parents=True)
        for name in ('Makefile', 'dform.asm', 'bootsect.a86', 'loader.a86'):
            shutil.copyfile(source / name, unit / name)
        dev = Path(work) / 'dev'
        dev.mkdir()
        shutil.copyfile(ROOT / 'dev/mac80.com', dev / 'mac80.com')
        subprocess.run(['make', 'check'], cwd=unit, timeout=30, check=True)
        for name in ('bootsect.bin', 'loader.bin', 'boottrk.bin', 'dform.com'):
            if (unit / name).read_bytes() != (source / name).read_bytes():
                raise AssertionError(f'{name} differs in isolation')
    print('PASS isolated dform.com', flush=True)


def check_hdmaint():
    source = ROOT / 'commands/hdmaint'
    with tempfile.TemporaryDirectory() as work:
        unit = Path(work)
        for name in ('Makefile', 'hdmain.plm', 'part.plm', 'volume.plm', 'hdio.asm',
                     'mbr.a86', 'bootsect.a86', 'loader.a86', 'bootchk.py'):
            shutil.copyfile(source / name, unit / name)
        subprocess.run(['make', 'check'], cwd=unit, timeout=60, check=True)
        if (unit / 'hdmaint.com').read_bytes() != (source / 'hdmaint.com').read_bytes():
            raise AssertionError('HDMAINT differs in isolation')
    print('PASS isolated hdmaint.com', flush=True)


if __name__ == '__main__':
    for target, inputs in UNITS.items():
        check(target, inputs)
    check_dform()
    check_hdmaint()
