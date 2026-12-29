"""One EDCONF / EDIX profile per invocation, on private TNYLPO files."""
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parents[1]
FACTORY = (HERE / 'edix.com').read_bytes()
EOF = b'\x1a'
SAVE, QUIT = b'\x13', b'\x11'


def run(program, *args, keys=b'', options=()):
    result = subprocess.run(['tnylpo', '-b', *options, program, *args], cwd=work, input=keys,
                            capture_output=True, timeout=8, check=True)
    assert not result.stderr, (program, args, result.stderr)
    return result.stdout.replace(b'\r\n', b'\n')


def configure(*args, keys=b''):
    # 18 KiB is the emulated system size. Loading a second whole COM
    # here used to make even listing the profile fail.
    return run(HERE / 'edconf.com', *args, keys=keys, options=('-m', '18'))


def apply(raw):
    """Only the 496-byte profile can change. CP/M writes full records."""
    config.write_bytes(raw)
    before = editor.read_bytes()
    others = {p.name: p.read_bytes() for p in work.iterdir() if p != editor}
    result = configure('edix.com', 'test.cfg')
    assert result == b'Configured.\n', result
    assert {p.name: p.read_bytes() for p in work.iterdir() if p != editor} == others
    installed = editor.read_bytes()
    assert len(installed) == len(before)
    assert installed[:11] == before[:11] and installed[499:] == before[499:]
    return installed


def edit(text, keys, expected, quit_key=QUIT):
    """Check execution and disk readback independently of the trace."""
    path = work / 'test.txt'
    path.write_bytes(text + EOF)
    out = run('edix.com', 'test.txt', keys=keys + quit_key)
    actual, marker, padding = path.read_bytes().partition(EOF)
    assert marker and actual == expected, (profile, keys, actual, expected)
    assert b'Saved' in out and b'Unsaved edits' not in out, (profile, keys)
    assert not (work / 'test.bak').exists() and not (work / 'test.$$$').exists()
    return out


# Independent console expectations. Do not derive the command bytes or the
# cursor addressing convention from the file being tested.
#               initialize + hide,      clear + show + reset,       erase line
SCREEN = {
    'ibmpc':  (b'\x1bn',           b'\x1bE\x1bm',                  b'\x1bK'),
    'vt52':   (b'\x1b=',           b'\x1bH\x1bJ\x1b>',             b'\x1bK'),
    'vt100':  (b'\x1b=',           b'\x1b[2J\x1b[H\x1b>',          b'\x1b[K'),
    'ansi':   (b'\x1b=\x1b[?25l',  b'\x1b[2J\x1b[H\x1b[?25h\x1b>', b'\x1b[K'),
    'h19':    (b'\x1b=\x1bx5',     b'\x1bE\x1by5\x1b>',            b'\x1bK'),
    'adm3a':  (b'\x1a',            b'\x1a',                      b' ' * 78),
    'tvi925': (b'',               b'\x1b+',                     b'\x1bT'),
    'kaypro': (b'',               b'\x1a',                      b'\x18'),
}


def terminal():
    legacy = profile in ('adm3a', 'tvi925', 'kaypro')
    ansi = profile in ('ansi', 'vt100')

    def at(y, x):
        if ansi:
            return f'\x1b[{y+1};{x+1}H'.encode()
        return (b'\x1b=' if legacy else b'\x1bY') + bytes([32 + y, 32 + x])

    prefix = b'\x1b[' if ansi else b'\x1b'
    # TNYLPO -b maps LF input to CR. On a two-line file we use Page
    # Down here. The PCE guest checks real Ctrl-J on all four profiles.
    right, down = (b'\x0c', b'\x05') if legacy else (prefix + b'C', prefix + b'B')
    help_key = b'\x0f' if legacy else b'\x0c'
    start, finish, erase = SCREEN[profile]
    out = edit(b'ab\r\ncd', help_key + b' ' + right + down + b'!' + SAVE, b'ab\r\nc!d')
    assert out.startswith(start + at(0, 0) + b'ab' + erase + at(1, 0) + b'cd')
    assert at(23, 0) + b'EDIX  TEST.TXT' in out and at(1, 1) in out
    assert b'EDIX Help' in out and b'^D Ignore case' in out
    assert out.rstrip(b'\n').endswith(finish)
    out = edit(b'abc', b'\x02' + right + b'\x03\x16' + SAVE, b'aabc')
    if ansi:
        assert b'\x1b[7ma\x1b[0m' in out
    elif profile in ('h19', 'ibmpc'):
        assert b'\x1bpa\x1bq' in out
    else:
        assert b'\x1bp' not in out and b'\x1b[7m' not in out
    if profile in ('vt52', 'h19', 'vt100', 'ansi'):
        pad = b'\x1bO' if ansi else b'\x1b?'
        pf = b'\x1bO' if ansi else b'\x1b'
        out = edit(b'ab', pf + b'P ' + pad + b'v' + pad + b'M' + b'9' + pf + b'Q',
                   b'a\r\n9b', pf + b'R')
        assert b'EDIX Help' in out
    if profile == 'tvi925':
        out = edit(b'ab', b'\x01@\r 9\x01A\r', b'9ab', b'\x01B\r')
        assert b'EDIX Help' in out


# This inventory is independent of the installed profile and its listing.
# Check every sequence, including primary order, against the keyboard
# families. A deleted key must fail even if all remaining keys still work.
def keyboard(name):
    keys = {
        'SAVE': [SAVE], 'QUIT': [QUIT], 'HELP': [b'\x0c'],
        'SELECT': [b'\x02'], 'COPY': [b'\x03'], 'CUT': [b'\x18'],
        'PASTE': [b'\x16'], 'FIND': [b'\x06'], 'IGNORECASE': [b'\x04'],
        'NEXT': [b'\x0e'], 'PREVIOUS': [b'\x10'], 'TAB': [b'\t'],
        'ENTER': [b'\r'], 'CANCEL': [b'\x1b'], 'BACKSPACE': [b'\x08'],
        'DELETE': [b'\x7f'],
    }
    legacy = name in ('adm3a', 'kaypro', 'tvi925')
    ansi = name in ('ansi', 'vt100')
    if legacy:
        keys.update(UP=[b'\x0b'], DOWN=[b'\n'], LEFT=[b'\x08'], RIGHT=[b'\x0c'],
                    HOME=[b'\x1e'], END=[b'\x1d'], PAGEUP=[b'\x12'], PAGEDOWN=[b'\x05'],
                    INSERT=[b'\x1bI'], DELETE=[b'\x07'], BACKSPACE=[b'\x7f'], HELP=[b'\x0f'])
        if name == 'tvi925':
            for key, letter in zip(('HELP', 'SAVE', 'QUIT'), b'@AB'):
                keys[key].append(bytes([1, letter, 13]))
            keys['IGNORE'] = [bytes([1, c, 13]) for c in b'CDEFGHIJ' + bytes([96]) + b'abcdefghij']
        return keys

    for key, letter in zip(('UP', 'DOWN', 'LEFT', 'RIGHT'), b'ABDC'):
        keys[key] = [prefix + bytes([letter]) for prefix in
                     ((b'\x1b[', b'\x1bO') if ansi else (b'\x1b',))]
    if name == 'ibmpc':
        keys.update(HOME=[b'\x1bH'], END=[EOF], PAGEUP=[b'\x1bI'], PAGEDOWN=[b'\n'],
                    INSERT=[b'\x1bL'])
        return keys
    if name == 'ansi':
        keys.update(HOME=[b'\x1b[H', b'\x1bOH', b'\x1b[1~'],
                    END=[b'\x1b[F', b'\x1bOF', b'\x1b[4~'],
                    PAGEUP=[b'\x1b[5~'], PAGEDOWN=[b'\x1b[6~'],
                    INSERT=[b'\x1b[2~'], DELETE=[b'\x1b[3~'], BACKSPACE=[b'\x7f', b'\x08'])
    pad = b'\x1bO' if ansi else b'\x1b?'
    for key, letter in zip(('UP', 'DOWN', 'LEFT', 'RIGHT', 'HOME', 'END', 'PAGEUP',
                            'PAGEDOWN', 'INSERT', 'DELETE', 'ENTER'), b'xrtvwqyspnM'):
        keys.setdefault(key, []).append(pad + bytes([letter]))
    if name == 'h19':
        keys['HOME'].append(b'\x1bH')
    for key, letter in zip(('HELP', 'SAVE', 'QUIT'), b'PQR'):
        keys[key].append((b'\x1bO' if ansi else b'\x1b') + bytes([letter]))
    keys['IGNORE'] = [pad + b'u']
    if ansi:
        keys['IGNORE'] += [pad + bytes([c]) for c in b'Slm']
    if name == 'ansi':
        keys['IGNORE'] += [b'\x1b[E', b'\x1bOE', b'\x1b[Z', b'\x1bOj', b'\x1bOk', b'\x1bOo', b'\x1bOX', b'\x1bO ', b'\x1bOI']
        keys['IGNORE'] += [f'\x1b[{n}~'.encode() for n in (15, 17, 18, 19, 20, 21, 23, 24)]
    if name == 'h19':
        keys['IGNORE'] += [b'\x1b' + bytes([letter]) for letter in b'STUVW']
    return keys


def bindings(unix):
    """Exercise each shipped sequence against its action's editing result."""
    keys = {}
    for line in unix.decode().split('[KEYS]\n')[1].splitlines():
        if line != '[COMMANDS]':
            name, code = line.split('=')
            keys.setdefault(name, []).append(bytes.fromhex(code))
    expected_keys = keyboard(profile)
    for action in set(keys) | set(expected_keys):
        assert keys.get(action) == expected_keys.get(action), (
            profile, action, 'expected', expected_keys.get(action), 'got', keys.get(action))
    right, down = keys['RIGHT'][0], keys['DOWN'][0]
    if down == b'\n':
        assert profile in ('adm3a', 'tvi925', 'kaypro')
        down = keys['PAGEDOWN'][0]
    page = b'x\r\n' * 23
    # Initial text, prefix keys, suffix keys, saved text.
    cases = {
        'UP': (b'a\r\nb', down, b'!', b'!a\r\nb'),
        'DOWN': (b'a\r\nb', b'', b'!', b'a\r\n!b'),
        'LEFT': (b'ab', right, b'!', b'!ab'),
        'RIGHT': (b'ab', b'', b'!', b'a!b'),
        'HOME': (b'ab', right * 2, b'!', b'!ab'),
        'END': (b'ab', b'', b'!', b'ab!'),
        'PAGEUP': (page + b'z', down * 23, b'!', b'!' + page + b'z'),
        'PAGEDOWN': (page + b'z', b'', b'!', page + b'!z'),
        'INSERT': (b'ab', b'', b'!', b'!ab'),
        'DELETE': (b'ab', b'', b'', b'b'),
        'BACKSPACE': (b'ab', right, b'', b'b'),
        'TAB': (b'ab', b'', b'', b'\tab'),
        'ENTER': (b'ab', right, b'', b'a\r\nb'),
        'CANCEL': (b'ab', b'\x02' + right, b'!', b'a!b'),
        'SELECT': (b'ab', b'', right + b'!', b'!b'),
        'COPY': (b'ab', b'\x02' + right, b'\x16', b'aab'),
        'CUT': (b'ab', b'\x02' + right, b'', b'b'),
        'PASTE': (b'ab', b'\x02' + right + b'\x03', b'', b'aab'),
        'FIND': (b'ab', b'', b'b\r!', b'a!'),
        'IGNORECASE': (b'aB', b'\x06\x13a\r', b'b\r!', b'a!'),
        'NEXT': (b'aba', b'\x06a\r', b'!', b'ab!'),
        'PREVIOUS': (b'abaca', b'\x06a\r', b'!', b'abac!'),
    }
    assert set(keys) - {'IGNORE'} == set(cases) | {'SAVE', 'QUIT', 'HELP'}
    for action, sequences in keys.items():
        for code in sequences:
            if code == b'\n':
                assert action == ('PAGEDOWN' if profile == 'ibmpc' else 'DOWN')
                continue  # Checked in test_edix.py with the real PC console.
            if action == 'IGNORE':
                # No insertion, no cancellation of a selection and no
                # effect on an in-progress search or the next character.
                edit(b'abc', code + b'!' + SAVE, b'!abc')
                edit(b'ab', b'\x02' + right + code + b'!' + SAVE, b'!b')
                edit(b'ab', b'\x06' + code + b'b\r!' + SAVE, b'a!')
            elif action == 'SAVE':
                edit(b'', b'!' + code, b'!')
            elif action == 'QUIT':
                edit(b'', b'!' + SAVE, b'!', code)
            elif action == 'HELP':
                assert b'EDIX Help' in edit(b'', code + b' !' + SAVE, b'!')
            else:
                text, before, after, expected = cases[action]
                edit(text, before + code + after + SAVE, expected)
    return sum(code != b'\n' for group in keys.values() for code in group)


def check_profile():
    raw = (HERE / (profile + '.cfg')).read_bytes()
    unix = raw[:-1].replace(b'\r\n', b'\n')
    assert unix.endswith(b'\n') and b'\r' not in unix and EOF not in unix
    assert raw == unix.replace(b'\n', b'\r\n') + EOF, profile + '.cfg must use CRLF and ^Z'
    if profile == 'ibmpc':
        assert configure('edix.com', '/l') == unix
        prompt = b'; More - Space to continue, Esc to stop\n'
        paged = configure('edix.com', keys=b'  ')
        assert paged.count(prompt) == 2 and paged.replace(prompt, b'') == unix
        assert configure('edix.com', keys=b'\x1b') == paged.split(prompt)[0] + prompt
        assert apply((HERE / 'vt100.cfg').read_bytes()) != FACTORY
    result = apply(raw)
    assert configure('edix.com', '/l') == unix
    assert apply(unix) == result and configure('edix.com', '/l') == unix
    if profile == 'ibmpc':
        assert result == FACTORY
    (HERE / 'tests/work' / (profile + '.com')).write_bytes(result)
    terminal()
    count = bindings(unix)
    print(f'PASS EDIX {profile.upper()} CP/M and Unix profiles, screen, {count} bindings and disk readback')


def memory():
    # Keep the application at 0100h. LIMIT.ASM changes the BDOS vector,
    # then jumps to the application's original entry. The unused bytes
    # after the COM are initially zero, including stack and static data.
    fixture = bytearray((HERE / 'tests/work/limit.com').read_bytes())
    for name, args in [('edix', ['test.txt']), ('edconf', ['edix.com', '/l'])]:
        image = (HERE / (name + '.com')).read_bytes()
        assert image[0] == 0xc3
        program = fixture.copy()
        program[3:len(image)] = image[3:]
        program[0x7f02:0x7f04] = image[1:3]
        end = 0x100 + len(image)
        # One limit falls within the 128-byte stack, the other in DATA.
        for top in (end + 64, end + 256):
            program[0x7f00:0x7f02] = top.to_bytes(2, 'little')
            (work / 'limit.com').write_bytes(program)
            trace = run('limit.com', *args, keys=QUIT, options=('-e', 'r0-32767:ram'))
            assert trace == b'Not enough memory\n', (name, top, trace[:60])
            ram = (work / 'ram').read_bytes()
            assert ram[6:8] == top.to_bytes(2, 'little')
            assert not any(ram[end:top]) and not any(ram[top+3:0x8000]), name
        print(f'PASS {name.upper()} rejects short stack and data space before use')


def validation():
    source = (HERE / 'ibmpc.cfg').read_bytes()

    def refused(message, *args):
        before = {f.name: f.read_bytes() for f in work.iterdir()}
        output = configure(*args)
        assert message in output, (args, message, output)
        assert before == {f.name: f.read_bytes() for f in work.iterdir()}, args

    args = ('edix.com', 'test.cfg')
    refused(b'Cannot open configuration', *args)
    config.write_bytes(source)
    for bad in [(), ('edix.cmd',), ('edix.com', 'test.txt'), (*args, 'third'),
                ('edix.com', '/x'), ('edix.com', '/l', 'extra'), ('edi?.com',)]:
        refused(b'Usage:', *bad)
    print('PASS EDCONF missing file and command syntax')

    assert FACTORY[3:11] == b'EDIX-T02'
    for data in [FACTORY[:384], bytes(len(FACTORY)),
                 FACTORY[:3] + b'EDIX-T01' + FACTORY[11:]]:
        editor.write_bytes(data)
        refused(b'incompatible', *args)
        refused(b'incompatible', 'edix.com', '/l')
    print('PASS EDCONF refuses a wrong signature or unreadable profile records')

    # Listing needs readable bindings. Replacement needs only the signature.
    for offset, bad in [(11, b' ' * 16), (32, b'\xf0'), (162, b'Q'),
                        (167, b'A'), (28, b'\xff'), (161, b'\xff')]:
        editor.write_bytes(FACTORY[:offset] + bad + FACTORY[offset+len(bad):])
        refused(b'incompatible', 'edix.com', '/l')
        assert apply(source) == FACTORY
    # The executable beyond the table is opaque to EDCONF.
    editor.write_bytes(FACTORY[:499] + b'X' * 13 + bytes(128))
    assert apply((HERE / 'ansi.cfg').read_bytes())[11:27] != FACTORY[11:27]
    editor.write_bytes(FACTORY)
    print('PASS EDCONF replaces damaged profiles and preserves unrelated bytes')

    changes = [
        (b'NAME=', b'NA\rME='),
        (b'PREVIOUS=10', b'PREVIOUS=10\x00JUNK'),
        (b'SAVE=13', b'SAVE=ROW'),
        (b'WAIT=00', b'WAIT=ROW'),
        (b'WAIT=00', b'WAIT=00 01'),
        (b'NAME=IBM PC VT52', b'NAME='),
        (b'NAME=', b'NAME=0123456789ABCDEF'),
        (b'WAIT=00', b'WAIT=0G'),
        (b'WAIT=00', b'WAIT=00\nWAIT=00'),
        (b'[KEYS]', b'[BAD]'),
        (b'ROW+32', b'ROW+33'),
        (b'ROW+32', b'COL'),
        (b'CLEAR=1B 45', b'CLEAR='),
        (b'CLEAR=1B 45', b'CLEAR=1B 45\nCLEAR=1B 45'),
        (b'ERASEOL=1B 4B', b'ERASEOL=COL'),
        (b'INSERTLINE=1B 4C', b'INSERTLINE='),
        (b'REVERSE=1B 70', b'REVERSE='),
        (b'SHOWCURSOR=1B 6D', b'SHOWCURSOR='),
        (b'INIT=', b'INIT=' + b'01 ' * 11),
        (b'RESET=', b'RESET=' + b' ' * 100),
        (b'UP=1B 41', b'UP=1B 41 00'),
        (b'RIGHT=1B 43', b'RIGHT=1B 41'),
        (b'RIGHT=1B 43', b'RIGHT=1B 41 42'),
        (b'RIGHT=1B 43', b'RIGHT=41'),
        (b'RIGHT=1B 43', b'RIGHT=01 02 03 04 05 06 07 08 09'),
        (b'SAVE=13', b'SAVE=80'),
        (b'SAVE=13', b'SAVE='),
        (b'PREVIOUS=10', b''),
        (b'PREVIOUS=10', b'PREVIOUS=10\n' + b''.join(
            f'NEXT=1B 30 {n:02X}\n'.encode() for n in range(1, 61))),
    ]
    for old, new in changes:
        assert old in source
        config.write_bytes(source.replace(old, new))
        refused(b'Invalid configuration at line', *args)
    print(f'PASS EDCONF {len(changes)} malformed profiles refused without writing any files')

    # EDIX owns the status layout. A long label must still work in
    # the short status message and in the full Help display.
    apply(source.replace(b'SAVE=13', b'SAVE=01 41 42 43 44 45 46 47'))
    out = edit(b'ab', b'\x0c !\x01ABCDEFG', b'!ab')
    assert b'0141424344454647 save  Ctrl-Q quit' in out
    assert b'0141424344454647 Save' in out

    # A user-defined primary key must work in the status bar, Help and Find.
    remap = source.replace(b'SAVE=13', b'SAVE=01').replace(b'QUIT=11', b'QUIT=1C')
    remap = remap.replace(b'HELP=0C', b'HELP=1B 3F 58')
    # Put CR at byte 127 to force a CP/M record boundary before LF.
    apply(b';' + b'x' * 63 + b'\r\n;' + b'y' * 60 + b'\r\n' + remap)
    out = edit(b'ab', b'\x1b?X \x06\x01b\r!\x01', b'a!', b'\x1c')
    assert b'Ctrl-A save' in out and b'1B3F58 help' in out
    assert b'^A Save' in out and b'Find (exact case)' in out
    # Failed multibyte matching must replay every byte after the bare Esc.
    edit(b'ab', b'\x02\x1bC\x1b?Z\x01', b'a?Zb', b'\x1c')
    print('PASS EDIX custom controls, dynamic Help, Find and failed prefix replay')


profile = sys.argv[1]
with tempfile.TemporaryDirectory() as directory:
    work = Path(directory)
    editor = work / 'edix.com'
    config = work / 'test.cfg'
    editor.write_bytes(FACTORY)
    if profile == 'memory':
        memory()
    elif profile == 'invalid':
        validation()
    else:
        check_profile()
