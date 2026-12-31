"""Check EDIX terminal output and saved files with TNYLPO."""
from pathlib import Path
import re
import subprocess
import tempfile
import sys

HERE = Path(__file__).resolve().parents[1]

EDITOR = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / 'edix.com'


def paced(keys):
    """Separate keys with NUL, which BDOS 6 reports as no key. EDIX leaves out
    frames while keys are waiting, so each key then gets its own frame."""
    return re.sub(rb'\x1b.|[^\x1b]', lambda key: key.group() + b'\0', keys, flags=re.S)


def edit(text, keys, pace=paced):
    """Run one private editor session. Return the terminal trace and disk text."""
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / 'test.txt'
        path.write_bytes(text + b'\x1a')
        result = subprocess.run(['tnylpo', '-b', EDITOR, 'test.txt'],
                                cwd=work, input=pace(keys) + b'\x11', capture_output=True,
                                timeout=10, check=True)
        return result.stdout, path.read_bytes().split(b'\x1a', 1)[0]


# Full repaints hide and restore the cursor. Plain navigation uses ESC Y
# alone, so even an unchanged page of dense text costs four bytes per move.
def display(text, keys):
    return edit(text, keys)[0].split(b'\x1bm')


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
# Insert is a no-op on the PC. It must not repaint a selection. Extending
# one over a line break paints only the row whose cells changed.
frames = display(b'abc\r\nxyz', b'\x02' + down + b'\x1bL')
assert frames[-3] == b'\x1bn' + pos(0, 0) + b'\x1bpabc\x1bq\x1bp \x1bq\x1bK' + pos(1, 0), 'row below selection'
assert frames[-2] == pos(1, 0) + b'\x1bn\x1bE', 'Insert repainted selection'
print('PASS EDIX Insert preserves the selected row without redrawing it')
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
line = b'x' * 80 + b'\r\nNEXT'
save, find, again = b'\x13', b'\x06', b'\x0e'
_, actual = edit(line, end + b'z\x08' + left + down + b'!' + save)
assert actual == line + b'!', 'Down after Backspace at wrap'
print('PASS EDIX navigation and saved text after Backspace at column 80')

# The 17th character must not turn a failed search into a selected prefix.
pattern = b'abcdefghijklmnop'
screen, actual = edit(pattern + b'Z', find + pattern + b'\r!' + save)
assert b'Found' in screen and actual == b'!Z'
screen, actual = edit(pattern + b'Z', find + pattern + b'Qextra\r!' + save)
assert b'Max 16' in screen and b'Search cancelled' in screen
assert actual == b'!' + pattern + b'Z', 'overlong pattern selected or inserted text'
print('PASS EDIX 16-character search and rejection of overlong input')

# Cancel must restore both the literal pattern and its case setting.
text = b'one ONE one'
for cancel in (b'\x11', b'\x1b'):
    screen, actual = edit(text, find + b'one\r' + find + b'new\x13' + cancel + again + b'!' + save)
    assert b'Search cancelled' in screen and actual == b'one ! one'
screen, actual = edit(text, find + b'\x13one\r\x04one\r!' + save)
assert b'Find (exact case)' in screen and actual == b'one ! one', 'Ctrl-D ignores case'
_, actual = edit(text, find + b'one\r\x10!' + save)
assert actual == b'one ONE !', 'previous match across file start'
print('PASS EDIX search cancellation, case and previous match')

_, actual = edit(b'abcd\r\nx\r\n123456', end + down * 2 + b'!' + save)
assert actual == b'abcd\r\nx\r\n1234!56', 'lost column across a short row'
_, actual = edit(b'x' * 2401, end + b'\x1bI!' + save)
assert actual == b'x' * 561 + b'!' + b'x' * 1840, 'Page Up by 23 wrapped rows'
print('PASS EDIX preferred column and wrapped Page Up')

for keys, expected in [(right + b'\x7f', b'ac'), (right + b'\x08', b'bc'),
                       (b'\x02' + right + b'\x1bx', b'axbc'),
                       (b'\x02' + right + b'\x0c\x1bx', b'xbc')]:
    screen, actual = edit(b'abc', keys + save)
    assert actual == expected, (keys, actual)
    if b'\x0c' in keys:
        assert b'EDIX Help' in screen and screen.count(b'\x1bpa\x1bq') >= 2
print('PASS EDIX forward delete, backspace, Esc and selection across Help')
