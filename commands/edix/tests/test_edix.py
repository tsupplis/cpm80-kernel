"""Exercise the production COM on a disposable CP/M-80 boot disk."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
restore = '--restore' in sys.argv
sys.path.insert(0, str(ROOT / 'tests'))
from test_cpmboot import attach_roms, guest


def profile_test(name):
    """Boot from scratch so a prior status line cannot satisfy a wait.
    The PC does not render foreign cursor addressing. Verify those bytes
    in test_profiles.py and check the guest's saved files here.
    """
    def run_list(image):
        return subprocess.check_output(['cpmls', *copy[1:-1], image], cwd=folder).splitlines()

    run(*copy, HERE / 'edconf.com', HERE / (name + '.cfg'), '0:')
    (folder / 'move.txt').write_bytes(b'one\r\ntwo\r\nthree\x1a')
    run(*copy, 'move.txt', '0:MOVE.TXT')
    run(sys.executable, twist, 'twist', 'logical.img', 'boot.img')
    with guest(folder) as console:
        console.wait('A>', prompt=True)
        console.command('edconf edix.com ' + name + '.cfg')
        console.wait('Configured.', prompt=True)
        console.command('edix move.txt')
        # Multiple Ctrl- labels on startup, even if one straddles a PC row.
        if name == 'h19':
            # H19's ESC y 5 (show cursor) selects video mode on the PC.
            # The final '5' is visible after the repaint, the status is
            # erased. Check completion by CCP return and disk readback.
            assert console.wait('5' + ' ' * 79).startswith('5')
        else:
            screen = console.wait('Ctrl-')
            assert 'EDIX  MOVE.TXT' in screen.replace('\n', '')
        if name == 'tvi925':
            # F4 used to insert a C and a newline before the next key.
            console.send('key +Ctrl a -Ctrl\nc 10000\nkey +Shift c -Shift\nc 10000\nkey Return\nc 700000')
        if name in ('adm3a', 'tvi925', 'kaypro', 'ibmpc'):
            # TNYLPO line mode translates LF to CR. Send real Ctrl-J here.
            console.send('key +Ctrl j -Ctrl\nc 350000')
            expected = b'one\r\ntwo\r\nzthree' if name == 'ibmpc' else b'one\r\nztwo\r\nthree'
        elif name in ('vt52', 'h19'):
            console.send('key Down\nc 350000')
            expected = b'one\r\nztwo\r\nthree'
        else:
            # The PC keyboard cannot generate CSI cursor sequences.
            console.send('key +Ctrl f -Ctrl')
            console.wait('Find (any case)')
            console.command('two')
            console.wait('Found')
            expected = b'one\r\nz\r\nthree'
        console.send('key z\nc 350000\nkey +Ctrl s -Ctrl')
        if name != 'h19':
            console.wait('Saved')
        console.send('key +Ctrl q -Ctrl')
        console.wait('A>', prompt=name != 'h19')
    run(sys.executable, twist, 'untwist', 'boot.img', 'readback.img')
    assert sorted(run_list('readback.img')) == sorted(run_list('logical.img'))
    for file in ('move.txt', 'edix.com'):
        run(*copy[:-1], 'readback.img', '0:' + file, file)
    actual = (folder / 'move.txt').read_bytes().split(b'\x1a')[0]
    assert actual == expected, (name, actual)
    reference = (HERE / 'tests/work' / (name + '.com')).read_bytes()
    assert (folder / 'edix.com').read_bytes() == reference
    print('PASS EDIX V20', name.upper(), 'in-place installation, key input, save and disk readback')


with tempfile.TemporaryDirectory() as work:
    folder = Path(work)

    def run(*args):
        subprocess.run(args, cwd=folder, check=True, timeout=30)

    twist = ROOT / 'tools/pack_floppy_order.py'
    image = Path(sys.argv[1]).resolve()
    shutil.copy(ROOT / 'media/diskdefs', folder)
    run(sys.executable, twist, 'untwist', image, 'logical.img')
    copy = ['cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img']
    run(*copy, HERE / 'edix.com', '0:EDIX.COM')
    attach_roms(folder)
    (folder / 'test.cfg').write_text((image.parent / 'pce.cfg').read_text() +
                                     '\ndisk { drive=0 type="auto" file="boot.img" }\n')
    if '--profile' in sys.argv:
        profile_test(sys.argv[3])
        sys.exit(0)
    if restore:
        original_com = (HERE / 'edix.com').read_bytes()
        run(*copy, HERE / 'edconf.com', HERE / 'vt100.cfg', HERE / 'ibmpc.cfg', '0:')
        run(*copy, HERE / 'edix.com', '0:LOCKED.COM')
        for file, flag in [('edix.com', 's'), ('locked.com', 'r')]:
            run('cpmchattr', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', flag, '0:' + file)
    original = b'\tstart\r\n' + b'x'*138 + b'END\r\n'
    original += b'line\r\n'*19 + b'ROW TWENTY THREE\r\n'
    (folder / 'seed.txt').write_bytes(original + b'\x1a')
    run(*copy, 'seed.txt', '0:EDIT.TXT')
    (folder / 'clip.txt').write_bytes(b'first\r\nlast\r\n\x1a')
    run(*copy, 'clip.txt', '0:CLIP.TXT')
    page = ['x' * 80] + [f'ROW{n:02d}' for n in range(2, 26)]
    (folder / 'scroll.txt').write_bytes(('\r\n'.join(page) + '\x1a').encode())
    run(*copy, 'scroll.txt', '0:SCROLL.TXT')
    (folder / 'plain.txt').write_bytes(b'original\x1a')
    run(*copy, 'plain.txt', '0:12345678.TXT')
    for name, flag in [('hidden', 's'), ('locked', 'r')]:
        run(*copy, 'plain.txt', '0:' + name + '.txt')
        run('cpmchattr', '-T', 'raw', '-f', 'cpm86-320', 'logical.img',
            flag, '0:' + name + '.txt')
    # BDOS 28 write-protects the current disk until the next warm boot.
    (folder / 'protect.com').write_bytes(bytes.fromhex('0e 1c cd 05 00 c9'))
    run(*copy, 'protect.com', '0:PROTECT.COM')
    run(sys.executable, twist, 'twist', 'logical.img', 'boot.img')
    with guest(folder) as console:
        console.wait('A>', prompt=True)
        if restore:
            # Work only on this private floppy. Confirm that the first
            # installation really took effect before restoring IBM PC.
            console.command('edconf locked.com vt100.cfg')
            console.wait('Read-only editor', prompt=True)
            console.command('edconf edix.com vt100.cfg')
            console.wait('Configured.', prompt=True)
            console.command('edconf edix.com')
            more = '; More - Space to continue, Esc to stop'
            screen = console.wait(more, at_cursor=True)
            assert 'NAME=DEC VT100' in screen and 'POSITION=1B 5B ROW 3B COL 48' in screen
            console.send('key Space')
            console.wait('CANCEL=1B')
            console.wait(more, at_cursor=True)
            console.send('key Space')
            console.wait('PREVIOUS=10', prompt=True)
            console.command('edconf edix.com ibmpc.cfg')
            console.wait('Configured.', prompt=True)
        # The real CCP truncates long arguments in the default FCB.
        # An overlong name must not open the existing shorter file.
        for bad in ('123456789.txt', '12345678.txtx', 'edit.txt clip.txt'):
            console.command('edix ' + bad)
            console.wait('USAGE: EDIX filename')
            console.wait('A>', prompt=True)
        console.command('edix a:12345678.txt')
        screen = console.wait('Ctrl-L help')
        assert screen.startswith('original') and 'EDIX  12345678.TXT' in screen

        def keys(*names):
            for name in names:
                console.send('key ' + name + '\nc 350000')

        keys('+Ctrl l -Ctrl')
        screen = console.wait('Any key to return')
        assert screen.startswith('EDIX Help') and '^D Ignore case' in screen
        keys('Esc')
        assert console.wait('Ctrl-L help').startswith('original')
        keys('+Ctrl f -Ctrl')
        console.wait('Find (any case)')
        keys('Esc')
        console.wait('Search cancelled')
        keys('Right', 'Delete')
        assert console.wait('oiginal').startswith('oiginal')
        keys('+Ctrl q -Ctrl')
        console.wait('Unsaved edits')
        keys('+Ctrl q -Ctrl')
        console.wait('A>', prompt=True)
        print('PASS EDIX V20 filename validation, Help, standalone Esc and Del')

        console.command('edix edit.txt')
        screen = console.wait('Ctrl-S save')
        assert screen.splitlines()[2].startswith('x'*58 + 'END'), 'wrapped continuation'
        assert screen.splitlines()[22].startswith('ROW TWENTY THREE'), '23rd text row'
        assert 'EDIX  EDIT.TXT' in screen.splitlines()[23], 'combined status and help'
        # The help text starts in a fixed column: 6 + 12 name + 2 flag + 2 gap.
        assert screen.splitlines()[23].index('Ctrl-S save') == 22, 'clean status column'
        for key in ['Right', 'z', 'Return']:
            console.send('key ' + key + '\nc 350000')
        # Redraw is asynchronous. Wait for the complete second row.
        console.wait('\nstart')
        for key in ['Backspace', 'Down', 'End']:
            console.send('key ' + key + '\nc 350000')
        screen = console.wait('END')
        assert screen.splitlines()[23].index('Ctrl-S save') == 22, 'modified status column'
        assert ' *  Ctrl-S' in screen.splitlines()[23], 'modified flag'
        for key in ['Up', 'z', 'Down', 'q']:
            console.send('key ' + key + '\nc 350000')
        console.wait('ENDq')
        console.send('key +Ctrl s -Ctrl')
        assert 'EDIX  EDIT.TXT' in console.wait('Saved').splitlines()[23]
        console.send('key +Ctrl q -Ctrl')
        console.wait('A>', prompt=True)
        console.command('edix clip.txt')
        screen = console.wait('Ctrl-B select')
        assert screen.splitlines()[23].index('Ctrl-S save') == 22, 'short name status column'

        keys('Right', 'Right', 'Down', '+Ctrl b -Ctrl', 'Up', '+Ctrl c -Ctrl')
        console.wait('Copied')
        keys('Down', '+Ctrl b -Ctrl', 'Up', '+Ctrl x -Ctrl')
        console.wait('Cut')
        assert console.wait('fist').splitlines()[0].rstrip() == 'fist'
        keys('+Ctrl v -Ctrl', '+Ctrl b -Ctrl', 'Up', 'z')
        console.wait('fizst')
        keys('+Ctrl b -Ctrl', 'Left', '+Ctrl v -Ctrl', '+Ctrl s -Ctrl')
        console.wait('Saved')
        keys('+Ctrl q -Ctrl')
        console.wait('A>', prompt=True)
        # Verify the actual PC scroll region and status row, also when a
        # temporary continuation at column 80 pushes the next line down.
        console.command('edix scroll.txt')

        def viewport(lines):
            expected = '\n'.join(line.ljust(80) for line in lines) + '\nEDIX  SCROLL.TXT'
            screen = console.wait(expected)
            assert 'CP/M-80 V2.2 U0' in screen.splitlines()[24]

        viewport(page[:23])
        keys('End')
        viewport([page[0], ''] + page[1:22])
        keys('Left')
        viewport(page[:23])
        keys('Home', '+Ctrl j -Ctrl')  # LF, the CP/M-80 Page Down code
        viewport(page[1:24])
        keys('Down')
        viewport(page[2:25])
        keys(*(['Up'] * 23))
        viewport(page[1:24])
        keys('Up')
        viewport(page[:23])
        keys('+Ctrl q -Ctrl')
        console.wait('A>', prompt=True)
        print('PASS EDIX V20 scrolling in both directions and status rows')
        for name, expected in [('hidden', 'Saved'), ('locked', 'Read-only file')]:
            console.command('edix ' + name + '.txt')
            console.wait('Ctrl-S save')
            keys('z', '+Ctrl s -Ctrl')
            console.wait(expected)
            keys('+Ctrl q -Ctrl')
            if name == 'locked':
                console.wait('Unsaved edits')
                keys('+Ctrl q -Ctrl')
            console.wait('A>', prompt=True)
        # A write would end EDIX with a BDOS error and lose the text.
        console.command('protect')
        console.wait('A>', prompt=True)
        console.command('edix clip.txt')
        console.wait('Ctrl-S save')
        keys('z', '+Ctrl s -Ctrl')
        console.wait('Disk changed or read-only')
        keys('q')
        assert console.wait('zqfirst').startswith('zqfirst'), 'text kept after a refused save'
        keys('+Ctrl q -Ctrl')
        console.wait('Unsaved edits')
        keys('+Ctrl q -Ctrl')
        console.wait('A>', prompt=True)
        print('PASS EDIX V20 write-protected disk keeps the text')
    run(sys.executable, twist, 'untwist', 'boot.img', 'readback.img')
    directory = subprocess.check_output(
        ['cpmls', '-T', 'raw', '-f', 'cpm86-320', '-A', 'readback.img'],
        cwd=folder, text=True).lower().splitlines()
    assert any('s' in line.split()[0] for line in directory if line.endswith(' hidden.txt'))
    assert not any(line.endswith(('.$$$', '.$$b', '.bak')) for line in directory)
    if restore:
        assert any('s' in line.split()[0] for line in directory if line.endswith(' edix.com'))
        # cpmls -A shows SYS and archive flags. Read-only is a mode bit
        # reported by -l, where the write positions must be clear.
        modes = subprocess.check_output(
            ['cpmls', '-T', 'raw', '-f', 'cpm86-320', '-l', 'readback.img'],
            cwd=folder, text=True).lower().splitlines()
        assert any('w' not in line.split()[0] for line in modes if line.endswith(' locked.com'))
        for name in ('edix', 'locked'):
            run(*copy[:-1], 'readback.img', '0:' + name + '.com', name + '.com')
        assert (folder / 'locked.com').read_bytes() == original_com
        print('PASS EDCONF V20 read-only refusal and SYS preservation')
        assert (folder / 'edix.com').read_bytes() == original_com
        print('PASS EDCONF on CP/M-80, paged VT100 listing and byte-exact IBM PC restoration')
    for name, text in [('hidden', b'zoriginal'), ('locked', b'original'),
                       ('12345678', b'original')]:
        run(*copy[:-1], 'readback.img', '0:' + name + '.txt', 'actual.txt')
        assert (folder / 'actual.txt').read_bytes().split(b'\x1a')[0] == text
    print('PASS EDIX V20 system attribute, read-only refusal and final line')
    run(*copy[:-1], 'readback.img', '0:EDIT.TXT', 'actual.txt')
    assert (folder / 'actual.txt').read_bytes().split(b'\x1a')[0] == original.replace(b'start', b'zstart').replace(b'x'*138, b'x'*61+b'z'+b'x'*77).replace(b'END', b'ENDq')
    run(*copy[:-1], 'readback.img', '0:CLIP.TXT', 'clipout.txt')
    assert (folder / 'clipout.txt').read_bytes().split(b'\x1a')[0] == b'first\r\nlast\r\n'
    print('PASS EDIX V20 clipboard and disk readback')
    print('PASS EDIX V20 open, navigate, edit, save and disk readback')
