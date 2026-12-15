"""Each kernel source must build with only its public interfaces.

Run after make -C kernel check cpmboot.sys. Compare emitted files with the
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
    'pchdisk.h86': ('pchdisk.a86', 'pcio.lib'),
    'pcvideo.h86': ('pcvideo.a86', 'pcio.lib'),
    'lineedit.h86': ('lineedit.a86', 'pcio.lib'),
    'zcore.h86': ('zcore.a86', 'pcio.lib', 'map80.lib'),
    'boot.bin': ('boot.a86',),
    'loader.bin': ('loader.a86',),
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


if __name__ == '__main__':
    for target, inputs in UNITS.items():
        check(target, inputs)
