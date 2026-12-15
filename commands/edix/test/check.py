"""Exercise the production COM on a disposable CP/M-80 boot disk."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from cpmboot import attach_roms, guest

with tempfile.TemporaryDirectory() as work:
    folder = Path(work)

    def run(*args):
        subprocess.run(args, cwd=folder, check=True, timeout=30)

    twist = ROOT / 'tools/pack_floppy_order.py'
    image = ROOT / 'media/cpm80-320.img'
    shutil.copy(ROOT / 'media/diskdefs', folder)
    run(sys.executable, twist, 'untwist', image, 'logical.img')
    copy = ['cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img']
    run(*copy, '0:EDIX.COM', 'distributed.com')
    assert (folder / 'distributed.com').read_bytes()[:(HERE / 'edix.com').stat().st_size] == (HERE / 'edix.com').read_bytes()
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
    for name, flag in [('hidden', 's'), ('locked', 'r')]:
        run(*copy, 'plain.txt', '0:' + name + '.txt')
        run('cpmchattr', '-T', 'raw', '-f', 'cpm86-320', 'logical.img',
            flag, '0:' + name + '.txt')
    run(sys.executable, twist, 'twist', 'logical.img', 'boot.img')
    attach_roms(folder)
    (folder / 'test.cfg').write_text((ROOT / 'media/cpm80.cfg').read_text() +
                                     '\ndisk { drive=0 type="auto" file="boot.img" }\n')
    with guest(folder) as console:
        console.wait('A>', prompt=True)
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

        def keys(*names):
            for name in names:
                console.send('key ' + name + '\nc 350000')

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
    run(sys.executable, twist, 'untwist', 'boot.img', 'readback.img')
    directory = subprocess.check_output(
        ['cpmls', '-T', 'raw', '-f', 'cpm86-320', '-A', 'readback.img'],
        cwd=folder, text=True).lower().splitlines()
    assert any('s' in line.split()[0] for line in directory if line.endswith(' hidden.txt'))
    assert not any(line.endswith(('.$$$', '.bak')) for line in directory)
    for name, text in [('hidden', b'zoriginal'), ('locked', b'original')]:
        run(*copy[:-1], 'readback.img', '0:' + name + '.txt', 'actual.txt')
        assert (folder / 'actual.txt').read_bytes().split(b'\x1a')[0] == text
    print('PASS EDIX V20 system attribute, read-only refusal and final line')
    run(*copy[:-1], 'readback.img', '0:EDIT.TXT', 'actual.txt')
    assert (folder / 'actual.txt').read_bytes().split(b'\x1a')[0] == original.replace(b'start', b'zstart').replace(b'x'*138, b'x'*61+b'z'+b'x'*77).replace(b'END', b'ENDq')
    run(*copy[:-1], 'readback.img', '0:CLIP.TXT', 'clipout.txt')
    assert (folder / 'clipout.txt').read_bytes().split(b'\x1a')[0] == b'first\r\nlast\r\n'
    print('PASS EDIX V20 clipboard and disk readback')
    print('PASS EDIX V20 open, navigate, edit, save and disk readback')

# Full repaints hide and restore the cursor. Plain navigation uses ESC Y
# alone, so even an unchanged page of dense text costs four bytes per move.
def display(text, keys):
    with tempfile.TemporaryDirectory() as work:
        (Path(work) / 'test.txt').write_bytes(text + b'\x1a')
        result = subprocess.run(['tnylpo', '-b', HERE / 'edix.com', 'test.txt'],
                                cwd=work, input=keys + b'\x11', capture_output=True,
                                timeout=10, check=True)
    return result.stdout.split(b'\x1bm')


def pos(y, x):
    return b'\x1bY' + bytes([32 + y, 32 + x])


right, left, down, up = b'\x1bC', b'\x1bD', b'\x1bB', b'\x1bA'
home, end = b'\x1bH', b'\x1a'
frames = display((b'x' * 70 + b'\r\n') * 23, right + down + end + home + up)
assert len(frames) == 3 and frames[0].endswith(pos(0, 0))
assert frames[1] == (pos(0, 1) + pos(1, 1) + pos(1, 70) + pos(1, 0) +
                     pos(0, 0) + b'\x1bn\x1bE'), 'unnecessary repaint on navigation'

frames = display(b'\t' + b'x' * 73, right + end + left + left + right)
assert frames[1] == (pos(0, 8) + pos(1, 1) + pos(1, 0) + pos(0, 79) +
                     pos(1, 0) + b'\x1bn\x1bE'), 'tab and wrap positions'

frames = display(b'', b'a' + left + b'\x11')
assert len(frames) == 5 and frames[2].startswith(pos(0, 0)), 'left after insert'
for frame, x in zip((frames[0], frames[1], frames[2][4:]), [0, 1, 0]):
    assert frame.startswith(b'\x1bn') and frame.endswith(pos(0, x))
assert frames[3] == b'\x1bn\x1bE', 'clear screen before restoring CCP cursor'
print('PASS EDIX cursor visibility and position across redraws')

# A line ending exactly at column 80 needs an extra row only while the
# cursor is at its end. The following text must move down and back up.
frames = display(b'x' * 80 + b'\r\nNEXT', end + left)
assert pos(1, 0) + b'NEXT' in frames[0]
# ESC M removes a row and ESC L inserts one. The paired operations keep
# row 23 fixed and move NEXT down to row 2 and back without reprinting it.
assert pos(22, 0) + b'\x1bM' + pos(1, 0) + b'\x1bL' in frames[1]
assert pos(1, 0) + b'\x1bM' + pos(22, 0) + b'\x1bL' in frames[2]
assert frames[1].endswith(pos(1, 0)) and frames[2].endswith(pos(0, 79))
frames = display(b'x' * 80, end + left)
assert frames[1].endswith(pos(1, 0)) and frames[2].endswith(pos(0, 79))

frames = display(b'a\r\n' * 23 + b'LAST', down * 23 + up)
assert frames[1].startswith(b''.join(pos(y, 0) for y in range(1, 23)) + b'\x1bn')
assert pos(22, 0) + b'LAST' in frames[1] and frames[1].endswith(pos(22, 0))
assert frames[2] == pos(21, 0) + b'\x1bn\x1bE'
frames = display(b'abc', b'\x02' + right + left)
assert b'\x1bpa\x1bq' in frames[2] and b'\x1bp' not in frames[3]
assert pos(1, 0) not in frames[2] and pos(23, 0) not in frames[2]
print('PASS EDIX navigation, wrapping, scrolling and selection')

frames = display(b'abc\r\nsecond', end + b'zy\x08\x11')
assert pos(23, 19) + b'*' in frames[1] and b'second' not in frames[1]
assert frames[2].startswith(b'y' + pos(0, 4) + b'\x1bK\x1bn' + pos(23, 0))
assert b'Unsaved edits' in frames[2] and frames[2].endswith(pos(0, 4))
frames = display(b'abc', b'\x06ax\x08\x13b\r')
assert frames[1].startswith(b'\x1bn' + pos(23, 0) + b'Find (any case)')
assert frames[2].startswith(b'ax\x1bD\x1bK\x1bn' + pos(23, 0) + b'Find (exact case): a')
assert frames[3].startswith(b'b\x1bn') and b'\x1bpab\x1bq' in frames[3]
assert b'Found' in frames[3] and frames[3].endswith(pos(0, 2))
print('PASS EDIX typing, backspace, Find and cursor visibility')

# Backspacing from 81 to 80 columns leaves a temporary cursor row. After
# Left, Down must reach the next file line rather than the old cursor row.
with tempfile.TemporaryDirectory() as work:
    path = Path(work) / 'wrap.txt'
    line = b'x' * 80 + b'\r\nNEXT'
    path.write_bytes(line + b'\x1a')
    keys = end + b'z\x08' + left + down + b'!\x13\x11'
    subprocess.run(['tnylpo', '-b', HERE / 'edix.com', 'wrap.txt'], cwd=work,
                   input=keys, capture_output=True, timeout=10, check=True)
    assert path.read_bytes().split(b'\x1a', 1)[0] == line + b'!', 'Down after Backspace at wrap'
    print('PASS EDIX navigation and saved text after Backspace at column 80')
