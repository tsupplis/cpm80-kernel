"""Run GO80 on disposable PC media. Use --cpm86 for another PC build."""
import argparse
from pathlib import Path
import struct
import tempfile

from test_cpmboot import COMMANDS, KERNEL, REF, guest, run_case


def reject(image, message, cpu='v20', user=0, concurrent=False, line='go80'):
    def exercise(console, screen):
        console.command(line)
        screen = console.wait(message, prompt=True)
        assert 'CP/M-80 V2.2 U0' not in screen, screen

    files = {'GO80.CMD': command}
    if image is not None:
        files[f'{user}:CPM80.SYS'] = image
    with tempfile.TemporaryDirectory() as tmp:
        run_case(Path(tmp), REF / 'ccpm.sys' if concurrent else host, (), None,
                 'Console=0' if concurrent else 'Memory (Kb)', cpu=cpu, extra=files,
                 boot_name='CCPM.SYS' if concurrent else 'CPM.SYS', after=exercise)
    print(f'PASS {cpu} user {user} {line} {message}', flush=True)


def hard_disk(system, name=b'CPM80   SYS'):
    """18 cylinders, 4 heads, 16 sectors. One DR partition, 256 2K blocks."""
    disk = bytearray(18 * 4 * 16 * 512)
    struct.pack_into('<8BII', disk, 446, 0, 0, 1, 1, 0xdb, 3, 16, 17, 64, 17*64)
    disk[510:512] = b'\x55\xaa'
    label = memoryview(disk)[67*512:68*512]
    struct.pack_into('<HH4B', label, 33, 1, 17, 4, 16, 0, 4)
    struct.pack_into('<HBBBHHHHH', label, 41, 64, 4, 15, 1, 255, 63, 0x80, 0x8000, 8)
    struct.pack_into('<4H', label, 64, 16, 0, 0, 255)
    struct.pack_into('<H', label, 510, -sum(struct.unpack('<256H', label)) & 65535)
    data = memoryview(disk)[128*512:]
    data[:2048] = b'\xe5' * 2048
    block = 1
    files = [(name, system), (b'BEFORE  TXT', b'ON C DRIVE\r\n\x1a'),
             (b'CPM     SYS', (KERNEL / 'cpmboot.sys').read_bytes())]
    for i, (name, payload) in enumerate(files):
        blocks = (len(payload) + 2047) // 2048
        records = (len(payload) + 127) // 128
        extent, last = divmod(records - 1, 128)
        struct.pack_into('<B11sB2xB16s', data, i*32, 0, name, extent, last+1,
                         bytes(range(block, block+blocks)))
        data[block*2048:block*2048+len(payload)] = payload
        block += blocks
    return disk


def consumed(c):
    # The next monitor save in wait() completes after this one.
    c.send('save "request.bin" bin 0:9000 8')
    c.wait('', timeout=3)
    assert (c.folder / 'request.bin').read_bytes() == bytes(8), 'request survived boot'


def check_vectors(folder):
    # PCE's IBM XT ROM reinstalls its own divide/break/tick handlers
    # and clears the old BDOS and disk extension. Only CP/M-80 owns 1E.
    old, new = [list(struct.iter_unpack('<HH', (folder / name).read_bytes()))
                for name in ('before.bin', 'after.bin')]
    for n in (0, 0x1b, 0x1c):
        assert old[n][1] == 0x51 and new[n][1] == 0xf000, (n, old[n], new[n])
    for n in (0xe0, 0xe6):
        assert old[n][1] == 0x51 and new[n] == (0, 0), (n, old[n], new[n])
    assert old[0x1e] != new[0x1e] and new[0x1e][1] == 0x51
    assert new[0x80][0] == 0xf800 and new[0x82][1] == 0x51


def ramdisk(d):
    # Reboot the disposable floppy with 640 KiB and a 128 KiB M: disk.
    cfg = d / 'test.cfg'
    cfg.write_text(cfg.read_text().replace('size=128K', 'size=640K'))
    sector = bytearray(512)
    struct.pack_into('<HHBB', sector, 0, 0xddb2, 0x8000, 0, 0xcf)
    with (d / 'boot.img').open('r+b') as disk:
        disk.seek(512)
        disk.write(sector)
    with guest(d) as c:
        c.wait('Select 1 or 2:', at_cursor=True)
        c.send('key 2')
        c.wait('M:Disk (Kb) : 128', prompt=True)
        c.command('go80 [qx]')
        c.wait('Usage: GO80', prompt=True)
        c.command('go80')
        c.wait('Continue (Y/N)?', at_cursor=True)
        c.send('key n')
        c.wait('Cancelled.', prompt=True)
        c.command('go80')
        c.wait('Continue (Y/N)?', at_cursor=True)
        c.send('key y')
        c.wait('CP/M-80 V2.2 U0', prompt=True)
    print('PASS M: RAM disk cancellation and confirmation', flush=True)
    for line in ('go80 [q', 'go80 [q]'):
        with guest(d) as c:
            c.wait('Select 1 or 2:', at_cursor=True)
            c.send('key 2')
            c.wait('M:Disk (Kb) : 128', prompt=True)
            c.command(line)
            screen = c.wait('CP/M-80 V2.2 U0', prompt=True, timeout=10)
            assert 'Loading CPM80.SYS...' in screen, screen
        print(f'PASS {line} with M: and no confirmation input', flush=True)

    for reply, message in (('y', 'Pending writes'), ('n', 'Cancelled.')):
        # The BIOS normally has a clean track after the selector read.
        # Change one cached byte on this disposable disk just before exit.
        expected = bytearray((d / 'boot.img').read_bytes())
        with guest(d) as c:
            c.wait('Select 1 or 2:', at_cursor=True)
            c.send('key 2')
            c.wait('M:Disk (Kb) : 128', prompt=True)
            c.command('go80')
            c.wait('Continue (Y/N)?', at_cursor=True)
            c.send('save "track.bin" bin 51:3be2 1000')
            c.wait('', timeout=3)
            track = (d / 'track.bin').read_bytes()
            assert len(track) == 4096 and expected.count(track) == 1
            start = expected.index(track)
            assert start % 4096 == 0
            expected[start + 4095] ^= 1
            c.send(f'e 51:4be1 {expected[start + 4095]:02x}')
            c.send('e 51:3a70 ff')
            c.send('save "dirty.bin" bin 51:3a70 1')
            c.wait('', timeout=3)
            assert (d / 'dirty.bin').read_bytes() == bytes([255])
            c.send('key ' + reply)
            c.wait(message, prompt=True)
        assert (d / 'boot.img').read_bytes() == expected, 'pending write lost or misdirected'
        print(f'PASS M: answer {reply}, cancelled with pending write saved', flush=True)


def switch(system, hard=False):
    drive = 'C>' if hard else 'A>'

    def exercise(c, screen):
        if hard:
            c.command('c:')
            c.wait(drive, at_cursor=True)
        c.command('ren after.txt=before.txt')
        c.wait(drive + 'ren after.txt=before.txt', timeout=6)
        c.wait(drive, at_cursor=True)
        c.send('save "before.bin" bin 0:0 400')
        c.command('a:go80' if hard else 'go80')
        if hard:
            # CP/M-86 is on A:, C: has both files but BIOS boots A:.
            # A different selector must discard C:'s request and prompt.
            c.wait('Select 1 or 2:', at_cursor=True, timeout=10)
            consumed(c)
            c.send('key 2')
            c.wait('Memory (Kb)', prompt=True)
            c.command('type c:after.txt')
            c.wait('ON C DRIVE', prompt=True)
            return
        screen = c.wait('CP/M-80 V2.2 U0', prompt=True, timeout=10)
        assert 'Loading CPM80.SYS...' in screen, screen
        consumed(c)
        c.send('save "after.bin" bin 0:0 400')
        c.command('type after.txt')
        c.wait('ON A DRIVE', prompt=True)
        c.command('dir')
        c.wait('CPM80    SYS', prompt=True)

    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        if hard:
            original = hard_disk(system)
            (d / 'hard.img').write_bytes(original)
        files = {'GO80.CMD': command, 'BEFORE.TXT': b'ON A DRIVE\r\n\x1a'}
        run_case(d, None, ('CPM80.SYS', 'CPM86.SYS'), '2', 'Memory (Kb)',
                 cpm86=host, extra=files, after=exercise,
                 hd_geometry=(18, 4, 16) if hard else None)
        if hard:
            # Only the name in the second directory entry may change.
            original[65536+33:65536+41] = b'AFTER   '
            assert (d / 'hard.img').read_bytes() == original
            print('PASS C: request discarded on A: and C: rename persisted', flush=True)
        else:
            check_vectors(d)
            print('PASS A: automatic warm boot, vectors, rename and readback', flush=True)
            ramdisk(d)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cpm86', type=Path, default=REF / 'cpm.sys')
    parser.add_argument('case')
    args = parser.parse_args()
    host = args.cpm86.resolve()
    system = (KERNEL / 'cpm80.sys').read_bytes()
    command = (COMMANDS / 'go80/go80.cmd').read_bytes()
    if args.case == 'hard':
        switch(system, hard=True)
    elif args.case == 'floppy':
        switch(system)
    elif args.case == 'standalone':
        reject(system, 'Install the warm-boot selector')
    elif args.case == 'missing':
        reject(None, 'CPM80.SYS not found')
    elif args.case == 'quiet':
        reject(None, 'CPM80.SYS not found', line='go80 [q]')
    elif args.case == 'user':
        reject(system, 'CPM80.SYS not found', user=1)
    elif args.case == 'short':
        reject(system[:-128], 'Invalid or incomplete')
    elif args.case == 'renamed':
        reject((REF / 'cpm.sys').read_bytes(), 'Invalid or incomplete')
    elif args.case == 'signature':
        corrupt = bytearray(system)
        corrupt[128 + 0x1733] ^= 1  # Damage DF32 in the disposable kernel.
        reject(corrupt, 'Invalid or incomplete')
    elif args.case == '8088':
        reject(system, 'GO80 requires an NEC V20/V30', cpu='8088')
    elif args.case == 'concurrent':
        reject(system, 'GO80 requires a compatible CP/M-86 BIOS', concurrent=True)
    else:
        parser.error(f'unknown GO80 case: {args.case}')
