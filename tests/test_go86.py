"""Exercise the native CP/M-80 GO86 gateway on disposable PCE media."""
import argparse
from pathlib import Path
import tempfile

from test_cpmboot import COMMANDS, KERNEL, REF, run_case
from test_go80 import consumed, hard_disk

COMMAND = (COMMANDS / 'go86/go86.com').read_bytes()
HOST_ERROR = 'GO86 requires CP/M-80 with warm restart support.'
SYSTEM = (REF / 'cpm.sys').read_bytes()


def switch(concurrent=False, attributed=()):
    def exercise(c, screen):
        c.wait('CP/M-80 V2.2 U0', prompt=True)
        c.command('ren after.txt=before.txt')
        c.wait('ren after.txt=before.txt', prompt=True)
        c.command('user 3')
        c.wait('CP/M-80 V2.2 U3', prompt=True)
        c.command('go86')
        screen = c.wait('Memory (Kb)', prompt=True, timeout=12)
        assert 'Select 1 or 2' not in screen and 'Loading CPM86.SYS...' in screen, screen
        consumed(c)
        c.send('save "vectors.bin" bin 0:0 400')
        c.command('type after.txt')
        c.wait('FROM CP/M-80', prompt=True)
        vectors = (c.folder / 'vectors.bin').read_bytes()
        assert vectors[0x200:0x204] == vectors[0x208:0x20c] == bytes(4)
        assert vectors[0x380:0x384] == bytes.fromhex('06 0b 51 00')
        c.command('ver80')
        screen = c.wait('TPA Size (', prompt=True)
        assert 'CP/M BDOS Version (' in screen and 'Machine (' in screen, screen
        c.command('go86')
        c.wait(HOST_ERROR, prompt=True)
        c.command('go80')
        screen = c.wait('CP/M-80 V2.2 U0', prompt=True, timeout=12)
        assert 'Loading CPM80.SYS...' in screen and 'Select 1 or 2' not in screen, screen
        consumed(c)

    names = ('CPM80.SYS', 'CPM86.SYS')
    if concurrent:
        names += ('CCPM86.SYS',)
    with tempfile.TemporaryDirectory() as tmp:
        run_case(Path(tmp), None, names, '1', 'A>', after=exercise, attributed=attributed,
                 extra={'GO86.COM': COMMAND, 'BEFORE.TXT': b'FROM CP/M-80\r\n\x1a',
                        'VER80.COM': (COMMANDS / 'ver80/ver80.com').read_bytes(),
                        'GO80.CMD': (COMMANDS / 'go80/go80.cmd').read_bytes()})
    print(f'PASS user 3 round trip, vectors and rename, CCP/M present={concurrent}, attributes={bool(attributed)}', flush=True)


def wrong_drive():
    def exercise(c, screen):
        c.wait('CP/M-80 V2.2 U0', prompt=True)
        c.command('c:')
        c.wait('C>', at_cursor=True)
        c.command('a:go86')
        c.wait('Select 1 or 2:', at_cursor=True, timeout=12)
        consumed(c)
        c.send('key 1')
        c.wait('CP/M-80 V2.2 U0', prompt=True)

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        disk = hard_disk(SYSTEM, b'CPM86   SYS')
        (folder / 'hard.img').write_bytes(disk)
        run_case(folder, None, ('CPM80.SYS', 'CPM86.SYS'), '1', 'A>',
                 hd_geometry=(18, 4, 16), extra={'GO86.COM': COMMAND}, after=exercise)
        assert (folder / 'hard.img').read_bytes() == disk
    print('PASS C: request discarded on A: and C: unchanged', flush=True)


def reject(label, message, files, direct=None, command='go86'):
    def exercise(c, screen):
        c.wait('A>', prompt=True)
        c.command(command)
        screen = c.wait(message, prompt=True, timeout=8)
        if direct != REF / 'cpm.sys':
            assert 'CP/M-80 V2.2 U0' in screen, screen

    with tempfile.TemporaryDirectory() as tmp:
        key = '1' if not direct and 'CPM86.SYS' in files else None
        run_case(Path(tmp), direct, () if direct else ('CPM80.SYS',), key,
                 'A>', cpu='v20', extra={'GO86.COM': COMMAND, **files}, after=exercise)
    print(f'PASS refused {label}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case')
    case = parser.parse_args().case
    if case == 'switch':
        switch()
    elif case == 'concurrent':
        switch(concurrent=True)
    elif case == 'attributes':
        switch(concurrent=True, attributed=(b'CPM80   SYS', b'CPM86   SYS'))
    elif case == 'drive':
        wrong_drive()
    elif case == 'cpm86':
        reject('CP/M-86', HOST_ERROR, {'CPM86.SYS': SYSTEM}, REF / 'cpm.sys')
    elif case == 'runz80':
        files = {'RUNZ80.COM': (COMMANDS / 'runz80/runz80.com').read_bytes(), 'CPM86.SYS': SYSTEM}
        reject('RUNZ80', HOST_ERROR, files, command='runz80 go86.com')
    elif case == 'missing':
        reject('missing target', 'CPM86.SYS not found', {})
    elif case == 'user':
        reject('user 1 target', 'CPM86.SYS not found', {'1:CPM86.SYS': SYSTEM})
    elif case == 'short':
        reject('truncated target', 'Invalid or incomplete', {'CPM86.SYS': SYSTEM[:-128]})
    elif case == 'renamed':
        reject('renamed CP/M-80', 'Invalid or incomplete',
               {'CPM86.SYS': (KERNEL / 'cpm80.sys').read_bytes()})
    elif case == 'standalone':
        reject('standalone boot', 'Install the GO86 selector',
               {'CPM86.SYS': SYSTEM}, KERNEL / 'cpm80.sys')
    else:
        parser.error(f'unknown GO86 case: {case}')
