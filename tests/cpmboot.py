"""Boot the 320K selector and direct kernel boot paths on PCE.

Pass the CP/M-86 reference project as the sole argument. Its cpm.sys,
media tools, diskdefs and PCE config are test inputs. Each test uses
a disposable floppy. Both kernels are installed byte for byte.
"""

import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

KERNEL = Path(__file__).resolve().parents[1] / 'kernel'


def run_case(ref, folder, direct, names, key, expected, format_floppy=False, hd_stage=None, hd_geometry=None):
    def run(*args):
        subprocess.run(args, cwd=folder, check=True, stdout=subprocess.DEVNULL)

    (folder / 'diskdefs').write_bytes((ref / 'diskdefs').read_bytes())
    run(sys.executable, ref / 'tools/mk320.py', 'logical.img', '--boot', KERNEL / 'boot.bin',
        '--loader', KERNEL / 'loader.bin', '--format', 'cpm86-320')
    files = {'CPM.SYS': direct or KERNEL / 'cpmboot.sys',
             'CPM80.SYS': KERNEL / 'cpm80.sys', 'CPM86.SYS': ref / 'cpm.sys'}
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
        # Output a byte stream directly via CBIOS CONOUT (WBOOT+9).
        # Wait in BDOS console input so the monitor can inspect attributes.
        shutil.copyfile(KERNEL.parent / 'tests/vt52.asm', folder / 'video.asm')
        run('tnylpo', '-n', KERNEL.parent / 'dev/mac.com', 'video')
        run('pcdev_hexcom', 'video')
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', 'video.com', '0:VIDEO.COM')
    if hd_stage:
        pip = KERNEL.parent / 'commands/pip/pip.com' if direct80 else ref / 'commands/pip/pip.cmd'
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', pip, '0:' + pip.name.upper())
        (folder / 'sample.txt').write_bytes(b'DR VOLUME INTERCHANGE OK\r\n\x1a')
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', 'sample.txt', '0:SAMPLE.TXT')
    if format_floppy:
        run('psi', '-n', '320', '-F', '165', '-o', 'target.psi')
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img',
            KERNEL.parent / 'commands/dform/dform.com', '0:DFORM.COM')
    run(sys.executable, ref / 'tools/cpm86twist.py', 'twist', 'logical.img', 'boot.img')
    cfg = (ref / 'cpm86-exp-320.cfg').read_text().replace('model = "8088"', 'model = "v20"')
    cfg = re.sub(r'(?m)^path\s*=.*', f'path = "{ref / "rom"}"', cfg)
    cfg = re.sub(r'disk\s*\{.*?\}', '', cfg, flags=re.S)
    cfg = cfg.replace('driver = "sdl"', 'driver = "null"').replace('sdl:lowpass=5000', 'null')
    if format_floppy:
        cfg += '\ndisk { drive=1 type="auto" file="target.psi" }\n'
    if hd_stage:
        cyl, heads, sectors = hd_geometry
        cfg = re.sub(r'floppy_disk_drives\s*=\s*\d+', 'floppy_disk_drives = 2', cfg)
        cfg += f'\ndisk {{ drive=128 type="image" file="hard.img" c={cyl} h={heads} s={sectors} }}\n'
    (folder / 'test.cfg').write_text(cfg + '\ndisk { drive=0 type="auto" file="boot.img" }\n')
    with (folder / 'pce.log').open('wb') as log:
        proc = subprocess.Popen(['pce-ibmpc', '-c', 'test.cfg', '-t', 'null', '-g', 'vga'],
                                cwd=folder, stdin=subprocess.PIPE, stdout=log, stderr=log)
        def send(command):
            proc.stdin.write((command + '\n').encode())
            proc.stdin.flush()

        def wait(marker, prompt=False, timeout=20, at_cursor=False):
            limit = time.monotonic() + timeout
            screen = ''
            frame = folder / 'screen.bin'
            while time.monotonic() < limit and proc.poll() is None:
                frame.unlink(missing_ok=True)
                send(f'c 200000\nsave "{frame}" bin b800:0 fa0')
                while time.monotonic() < limit and proc.poll() is None:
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

        def command(line):
            for char in line:
                keyname = {' ': 'Space', '.': 'Period', ':': '+Shift Semicolon -Shift', '=': 'Equal'}.get(char, char)
                send(f'key {keyname}\nc 10000')
            send('key Return')

        try:
            if key:
                wait('Select 1 or 2')
                send('key ' + key)
            screen = wait(expected)
            if not key:
                assert 'Select 1 or 2' not in screen, screen
            if expected == 'CP/M-80 2.2 for NEC V20':
                wait('A>')
                frame = (folder / 'screen.bin').read_bytes()
                title = expected.encode('ascii')
                assert frame[3840:3840+len(title)*2:2] == title, 'status text'
                assert frame[3841:3841+len(title)*2:2] == bytes([14])*len(title), 'status colour'
                command('dir')
                wait('CPM      SYS', prompt=True)
            if direct80:
                command('probe')
                wait('WARM BOOT TEST', prompt=True)
                command('save 1 copy.com')
                wait('save 1 copy.com', prompt=True)
                command('dir copy.com')
                wait('COPY     COM')
                command('video')
                wait('VT52 READY')
                frame = (folder / 'screen.bin').read_bytes()
                def cell(row, column):
                    i = 2 * (80 * row + column)
                    return frame[i:i+2]
                assert cell(5, 10) == b'X\x0e' and cell(5, 11) == b'Y\x07'
                assert cell(1, 0) == b'Z\x0e' and cell(23, 79) == b'Q\x07'
                assert frame[3840:3840+len(title)*2:2] == title
                send('key Return')
                wait('VT52 READY', prompt=True)
            if hd_stage:
                if hd_stage == 'seed':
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
                wait('DR VOLUME INTERCHANGE OK', prompt=True)
            if format_floppy:
                command('dform c:')
                wait('Usage: DFORM', prompt=True)
                command('dform b:')
                wait('Erase 320K floppy B: (Y/N)?')
                send('key n')
                wait('Cancelled.', prompt=True)
                command('dform b:')
                # Wait for the new prompt, beyond the previous cancellation.
                wait('Erase 320K floppy B: (Y/N)?', at_cursor=True)
                send('key y')
                wait('Format complete. Verified.', prompt=True, timeout=180)
        finally:
            if proc.poll() is None:
                send('q')
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
    if direct80:
        run(sys.executable, ref / 'tools/cpm86twist.py', 'untwist', 'boot.img', 'result.img')
        run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'result.img', '0:COPY.COM', 'copy.com')
        assert (folder / 'copy.com').read_bytes() == probe, 'SAVE payload differs'
    if format_floppy:
        run('psi', 'target.psi', '-O', 'raw', '-o', 'formatted.img')
        data = (folder / 'formatted.img').read_bytes()
        track = bytearray([0xe5]) * 4096
        boot = (KERNEL / 'boot.bin').read_bytes()
        loader = (KERNEL / 'loader.bin').read_bytes()
        track[:len(boot)] = boot
        track[511] = 1
        track[0x900:0x900+len(loader)] = loader
        assert data == track + bytes([0xe5]) * (327680-4096), 'Formatted disk differs'



def main():
    ref = Path(sys.argv[1]).resolve()
    both = ('CPM80.SYS', 'CPM86.SYS')
    cpm80 = 'CP/M-80 2.2 for NEC V20'
    if len(sys.argv) == 4 and sys.argv[2] == '--hard':
        original = Path(sys.argv[3]).read_bytes()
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
                direct = KERNEL / 'cpm80.sys' if phase == 'copy' else ref / 'cpm.sys'
                run_case(ref, d, direct, (), None, cpm80 if phase == 'copy' else 'A>',
                         hd_stage=phase, hd_geometry=geometry)
                print(f'PASS hard disk {phase}', flush=True)
            result = (d / 'hard.img').read_bytes()
            data_start = (cylinder+1)*heads*sectors*512
            end = 512*(int.from_bytes(entry[8:12], 'little')+int.from_bytes(entry[12:16], 'little'))
            assert result[:data_start] == original[:data_start] and result[end:] == original[end:]
        return
    if sys.argv[2:] == ['--dform']:
        with tempfile.TemporaryDirectory() as folder:
            run_case(ref, Path(folder), KERNEL / 'cpm80.sys', (), None, cpm80, format_floppy=True)
        print('PASS DFORM: rejected C:, cancelled B:, formatted B:, verified all 327680 bytes')
        return
    cases = [('direct CP/M-80', KERNEL / 'cpm80.sys', (), None, cpm80),
             ('direct CP/M-86', ref / 'cpm.sys', (), None, 'A>'),
             ('only CP/M-86', None, both[1:], None, 'A>'),
             ('only CP/M-80', None, both[:1], None, cpm80),
             ('select CP/M-86', None, both, '2', 'A>'),
             ('select CP/M-80', None, both, '1', cpm80),
             ('neither file', None, (), None, 'Missing CPM80.SYS and CPM86.SYS')]
    for label, direct, names, key, expected in cases:
        with tempfile.TemporaryDirectory() as folder:
            run_case(ref, Path(folder), direct, names, key, expected)
        print(f'PASS {label}', flush=True)


if __name__ == '__main__':
    main()
