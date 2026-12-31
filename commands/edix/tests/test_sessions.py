"""Compare random EDIX sessions with an independent editor and VT52 screen.

The incremental display, the full repaint after Help, the cursor and the
saved text must all match the model. Arguments: first seed and count."""
from pathlib import Path
import random
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parents[1]
first, count = int(sys.argv[1]), int(sys.argv[2])
W, H = 80, 23
UP, DOWN, LEFT, RIGHT, HOME, PAGEUP = (b'\x1b' + bytes([c]) for c in b'ABDCHI')
# TNYLPO turns LF into CR. Page Down gets an unused code in a private copy.
END, PAGEDOWN = b'\x1a', b'\x05'
MARK, COPY, CUT, PASTE, BACK, DELETE, ENTER, TAB = (bytes([c]) for c in b'\x02\x03\x18\x16\x08\x7f\r\t')
KEYS = ([UP] * 6 + [DOWN] * 9 + [LEFT] * 6 + [RIGHT] * 6 + [HOME] * 2 + [END] * 4 + [PAGEUP, PAGEDOWN] +
        [MARK] * 2 + [COPY, CUT, PASTE, PASTE] + [BACK] * 4 + [DELETE] * 3 + [ENTER] * 4 +
        [TAB, b'a', b'b', b'c', b'd'])
BLANK = (' ', 0)


class Terminal:
    """The VT52 subset in IBMPC.CFG. Each cell holds a character and reverse video."""
    def __init__(self, data):
        self.clear()
        self.reverse = 0
        i = 0
        while i < len(data):
            code = data[i]
            i += 1
            if code == 27:
                code = chr(data[i])
                i += 1
                if code == 'Y':
                    self.row, self.col = data[i] - 32, data[i + 1] - 32
                    i += 2
                elif code == 'E':
                    self.clear()
                elif code == 'K':
                    self.cells[self.row][self.col:] = [BLANK] * (W - self.col)
                elif code == 'M':
                    del self.cells[self.row]
                    self.cells.append([BLANK] * W)
                elif code == 'L':
                    self.cells.insert(self.row, [BLANK] * W)
                    self.cells.pop()
                elif code in 'pq':
                    self.reverse = int(code == 'p')
                else:
                    assert code in 'mn', 'unexpected ESC ' + code
            else:
                assert 32 <= code < 127 and 0 <= self.col < W and 0 <= self.row < 25, 'outside the screen'
                self.cells[self.row][self.col] = (chr(code), self.reverse)
                self.col += 1

    def clear(self):
        self.cells = [[BLANK] * W for _ in range(25)]
        self.row = self.col = 0


def tabbed(col, char):
    return 8 - col % 8 if char == '\t' else 1


class Editor:
    """The documented behaviour on a plain string."""
    def __init__(self, text):
        self.text, self.pos, self.anchor, self.clip, self.goal = text, 0, None, '', None

    def selection(self):
        ends = (self.pos, self.pos if self.anchor is None else self.anchor)
        return min(ends), max(ends)

    def replace(self, new):
        a, b = self.selection()
        self.text = self.text[:a] + new + self.text[b:]
        self.pos, self.anchor = a + len(new), None

    def rows(self):
        """Offsets and cells of all display rows. A cursor or a selected line
        break after a full row takes one more row."""
        a, b = self.selection()
        text, result, p = self.text, [], 0
        while True:
            start, cells = p, []
            while p < len(text) and len(cells) < W and text[p] != '\n':
                cells += [(' ' if text[p] == '\t' else text[p], int(a <= p < b))] * tabbed(len(cells), text[p])
                p += 1
            ends = p == len(text) or text[p] == '\n'
            marked = p < len(text) and ends and a <= p < b
            if len(cells) == W and (not ends or p == self.pos or marked):
                result.append((start, cells))
                continue
            if marked:
                cells.append((' ', 1))
            result.append((start, cells))
            if p == len(text):
                return result
            p += 1

    def cursor(self, rows):
        row = max(i for i, (start, _) in enumerate(rows) if start <= self.pos)
        col = 0
        for char in self.text[rows[row][0]:self.pos]:
            col += tabbed(col, char)
        return row, col

    def vertical(self, distance):
        rows = self.rows()
        row, col = self.cursor(rows)
        if self.goal is None:
            self.goal = col
        self.pos, col = rows[max(0, min(len(rows) - 1, row + distance))][0], 0
        while self.pos < len(self.text) and self.text[self.pos] != '\n':
            col += tabbed(col, self.text[self.pos])
            if col > self.goal:
                break
            self.pos += 1

    def key(self, key):
        distance = {UP: -1, DOWN: 1, PAGEUP: -H, PAGEDOWN: H}.get(key)
        if distance:
            return self.vertical(distance)
        self.goal = None
        a, b = self.selection()
        if key == LEFT:
            self.pos = max(0, self.pos - 1)
        elif key == RIGHT:
            self.pos = min(len(self.text), self.pos + 1)
        elif key == HOME:
            self.pos = self.text.rfind('\n', 0, self.pos) + 1
        elif key == END:
            self.pos = (self.text + '\n').index('\n', self.pos)
        elif key == MARK:
            self.anchor = self.pos if self.anchor is None else None
        elif key in (COPY, CUT):
            if a != b:
                self.clip = self.text[a:b]
                self.anchor = None if key == COPY else self.anchor
                if key == CUT:
                    self.replace('')
        elif key == PASTE:
            if self.clip:
                self.replace(self.clip)
        elif key in (BACK, DELETE):
            if a == b:
                if self.pos == (0 if key == BACK else len(self.text)):
                    return
                self.anchor = self.pos + (-1 if key == BACK else 1)
            self.replace('')
        else:
            self.replace({ENTER: '\n'}.get(key, key.decode()))


def session(seed):
    rand = random.Random(seed)
    kind, text = rand.randrange(3), ''
    for _ in range(rand.randrange(60)):
        size = rand.choice((0, 3, 20, 79, 80, 81, 160) if kind else (0, 5, 12))
        text += ''.join(rand.choice('abc de\t' if kind == 1 else 'abcdefg ') for _ in range(size)) + '\n'
    if rand.random() < .5:
        text = text.rstrip('\n')
    keys = []
    while len(keys) < 120:
        key = rand.choice(KEYS)
        keys += [key] * (rand.randrange(2, 28) if key in (UP, DOWN) and rand.random() < .3 else 1)
    model = Editor(text)
    for key in keys:
        model.key(key)
    # NUL reads as no key, so EDIX paints there. Elsewhere it can skip frames.
    sent = b''.join(key + (b'\0' if rand.random() < .6 else b'') for key in keys)
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        (folder / 'edix.com').write_bytes(EDITOR)
        (folder / 'test.txt').write_bytes(text.replace('\n', '\r\n').encode() + b'\x1a')
        out = subprocess.run(['tnylpo', '-b', 'edix.com', 'test.txt'], cwd=folder,
                             input=sent + b'\0\x13\x0cx\x0cx\x11\x11', capture_output=True, timeout=30).stdout
        saved = (folder / 'test.txt').read_bytes().split(b'\x1a')[0]
    assert saved.decode().replace('\r\n', '\n') == model.text, 'saved text'
    edited, repainted, _ = out.split(b'EDIX Help')
    edited = Terminal(edited[:edited.rindex(b'\x1bE')])
    repainted = repainted.split(b'to return', 1)[1]
    repainted = Terminal(repainted[:repainted.rindex(b'\x1bE')])
    rows = model.rows()
    row, col = model.cursor(rows)
    top = row - edited.row
    assert top >= 0, 'cursor row'
    expected = [(cells + [BLANK] * W)[:W] for _, cells in rows[top:top + H]]
    expected += [[BLANK] * W] * (H - len(expected))
    assert edited.cells[:H] == expected, 'edited screen'
    assert edited.col == col, 'cursor column'
    assert repainted.cells[:H] == expected, 'repainted screen'
    assert (repainted.row, repainted.col) == (edited.row, col), 'repainted cursor'


EDITOR = bytearray((HERE / 'edix.com').read_bytes())
EDITOR[EDITOR.index(b'\x08\x01\x0a', 160) + 2] = PAGEDOWN[0]
for seed in range(first, first + count):
    try:
        session(seed)
    except Exception as error:
        raise SystemExit(f'EDIX random session {seed}: {error}')
print(f'PASS EDIX {count} random sessions from seed {first}')
