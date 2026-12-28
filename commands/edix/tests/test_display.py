"""Check EDIX terminal output and saved files with TNYLPO."""
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parents[1]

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
