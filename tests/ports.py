"""Verify the shipped CP/M-80 BIOS against PCE's printer and COM1 terminal."""
import os
from pathlib import Path
import re
import select
import shutil
import subprocess
import sys
import tempfile
import tty

from cpmboot import ROOT, KERNEL, attach_roms, guest

TEXT = b'Line one\t123\r\nLine two\r\n'
BINARY = bytes([0, 0x1a, 0x80, 0xff])
REPLY = b'Serial input\r\nSecond line\r\n'


def command(con, line, expected=''):
    con.command(line)
    marker = 'A>' + line
    screen = con.wait(marker, prompt=True)
    reply = '\n'.join(screen.splitlines()[:24]).rsplit(marker, 1)[1]
    assert expected in reply and reply.strip().endswith('A>'), screen
    if not expected:
        assert reply.strip() == 'A>', screen


def transfer(con, fd):
    # The BIOS byte path must not treat a data byte as an error or EOF.
    for prefix in ('', 'runz80 '):
        con.command(prefix + 'ports')
        con.wait('LPT ready, serial echo>', at_cursor=True)
        assert os.write(fd, BINARY) == len(BINARY)
        con.wait('A>', at_cursor=True)
        assert select.select([fd], [], [], 3)[0], 'COM1 did not transmit'
        data = os.read(fd, 512)
        assert data == BINARY, data
    print('PASS LISTST and 8-bit COM1 loopback under both V20 and RUNZ80', flush=True)

    command(con, 'pip pun:=msg.txt')
    assert select.select([fd], [], [], 3)[0], 'No PUN output'
    data = os.read(fd, 512)
    assert data == bytes(40) + TEXT + b'\x1a' + bytes(40), data
    print('PASS PUN leader, text, EOF and trailer', flush=True)

    con.command('pip rx.txt=rdr:')
    con.wait('Reading RDR: until Ctrl-Z', at_cursor=True)
    assert os.write(fd, REPLY + b'\x1a') == len(REPLY) + 1
    con.wait('A>', at_cursor=True)
    con.command('pip keep.txt=rdr:')
    con.wait('Reading RDR: until Ctrl-Z', at_cursor=True)
    # Ordinary typeahead must not block a later cancellation.
    con.send('key x\nkey +Ctrl c -Ctrl')
    con.wait('READER STOPPED', prompt=True)
    command(con, 'ver80', 'TPA Size (58.2K)')


def check(folder):
    def run(*args):
        subprocess.run(args, cwd=folder, check=True, timeout=15, stdout=subprocess.PIPE)

    media = ROOT / 'media'
    attach_roms(folder)
    shutil.copyfile(media / 'diskdefs', folder / 'diskdefs')
    twist = (sys.executable, ROOT / 'tools/pack_floppy_order.py')
    copy = ('cpmcp', '-T', 'raw', '-f', 'cpm86-320')
    run(*twist, 'untwist', media / 'cpm80-320.img', 'disk')
    for name, source in [('cpm.sys', KERNEL / 'cpm80.sys'),
                         ('pip.com', ROOT / 'commands/pip/pip.com')]:
        run(*copy, 'disk', '0:' + name, name)
        data = (folder / name).read_bytes()
        ref = source.read_bytes()
        assert data.startswith(ref) and len(data) - len(ref) < 128, name
    shutil.copyfile(ROOT / 'tests/ports.asm', folder / 'ports.asm')
    run('tnylpo', '-n', ROOT / 'dev/mac80.com', 'ports')
    run('pcdev_hexcom', 'ports')
    assert (folder / 'ports.com').stat().st_size, 'Empty port test program'
    (folder / 'msg.txt').write_bytes(TEXT + b'\x1aignored')
    original = b'keep this file\r\n'.ljust(128, b'\x1a')
    (folder / 'keep.txt').write_bytes(original)
    run(*copy, 'disk', 'msg.txt', 'keep.txt', 'ports.com', '0:')
    # A failed command must stop this queue before the next copy runs.
    for name, line in [('print', 'PIP LST:=MSG.TXT'), ('send', 'PIP PUN:=MSG.TXT'),
                       ('copy', 'PIP B:COPY.TXT=A:MISSING.TXT')]:
        script = f'{line}\r\nPIP AFTER.TXT=MSG.TXT\r\n\x1a'
        (folder / (name + '.sub')).write_bytes(script.encode('ascii'))
        run(*copy, 'disk', name + '.sub', '0:')
    run(*twist, 'twist', 'disk', 'boot.img')
    cfg = (media / 'cpm80.cfg').read_text() + '\ndisk { drive=0 type="auto" file="boot.img" }\n'
    paper = folder / 'printer.txt'
    paper.write_bytes(b'previous\r\n')
    (folder / 'test.cfg').write_text(cfg)
    with guest(folder) as con:
        con.wait('CP/M-80 V2.2 U0', prompt=True)
        command(con, 'pip lst:=msg.txt')
        assert paper.read_bytes() == b'previous\r\n' + TEXT
        print('PASS LIST appended to LPT1 without writing file contents on screen', flush=True)
        command(con, 'pip prn:=msg.txt')
        formatted = b'\f     1: Line one        123\r\n     2: Line two\r\n'
        assert paper.read_bytes() == b'previous\r\n' + TEXT + formatted
        print('PASS PRN sent numbered lines with expanded tabs to the list device', flush=True)
        log = (folder / 'pce.log').read_text(errors='replace')
        path = re.search(r'char-pty: (\S+)', log)
        assert path, 'No COM1 terminal'
        fd = os.open(path[1], os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        try:
            tty.setraw(fd)
            transfer(con, fd)
        finally:
            os.close(fd)

    def user0_names(image):
        # Deleted entries retain their filename, but the user byte is E5h.
        directory = (folder / image).read_bytes()[4096:6144]
        return {bytes(b & 0x7f for b in directory[i+1:i+12])
                for i in range(0, len(directory), 32) if directory[i] == 0}

    def verify():
        run(*twist, 'untwist', 'boot.img', 'result')
        assert not any(n.endswith(b'$$$') for n in user0_names('result')), 'Abandoned PIP work file'
        for name, expected in [('keep.txt', original), ('rx.txt', REPLY.ljust(128, b'\x1a'))]:
            run(*copy, 'result', '0:' + name, 'extract')
            data = (folder / 'extract').read_bytes()
            assert data == expected, (name, data)

    verify()
    print('PASS RDR file and Ctrl-C cancellation preserved destination', flush=True)
    # Keep an independent queue on B to check cross-drive error cleanup.
    other = b'\x06USER 9'.ljust(128, b'\0')
    (folder / 'other.sub').write_bytes(other)
    shutil.copyfile(folder / 'disk', folder / 'second')
    run(*copy, 'second', 'other.sub', '0:$$$.SUB')
    run(*copy, 'second', 'keep.txt', '0:retry.$$$')
    run(*copy, 'second', 'keep.txt', '0:src.$$$')
    run(*twist, 'twist', 'second', 'second.img')
    cfg += 'disk { drive=1 type="auto" file="second.img" }\n'
    (folder / 'test.cfg').write_text(re.sub(r'^(parport|serial) .*$', '', cfg, flags=re.M))
    with guest(folder) as con:
        con.wait('CP/M-80 V2.2 U0', prompt=True)
        command(con, 'pip b:retry.txt=msg.txt')
        command(con, 'pip b:src.txt=b:src.$$$', 'SOURCE IS WORK FILE')
        command(con, 'pip b:src.txt=msg.txt,b:src.$$$', 'SOURCE IS WORK FILE')
        command(con, 'ports', 'LPT offline')
        command(con, 'pip lst:=msg.txt', 'LPT1 not ready')
        command(con, 'pip pun:=msg.txt', 'COM1 I/O error')
        command(con, 'pip rx.txt=rdr:', 'COM1 I/O error')
        command(con, 'ver80', 'TPA Size (58.2K)')
    verify()
    print('PASS missing devices reported errors and preserved the received file', flush=True)
    run(*twist, 'untwist', 'second.img', 'second.out')
    assert not user0_names('second.out').intersection({b'RETRY   $$$', b'SRC     TXT'})
    run(*copy, 'second.out', '0:src.$$$', 'saved.src')
    assert (folder / 'saved.src').read_bytes() == original
    run(*copy, 'second.out', '0:retry.txt', 'saved.retry')
    assert (folder / 'saved.retry').read_bytes().startswith((folder / 'msg.txt').read_bytes())
    print('PASS PIP reused stale work file and protected single and concatenated inputs', flush=True)

    for name, error in [('print', 'LPT1 not ready'), ('send', 'COM1 I/O error'),
                        ('copy', 'NO FILE: =A:MISSING.TXT')]:
        with guest(folder) as con:
            con.wait('CP/M-80 V2.2 U0', prompt=True)
            con.command('submit ' + name)
            screen = con.wait(error, prompt=True)
            assert 'PIP AFTER.TXT' not in screen, screen
        # A prompt can also precede a queued command. Check the disk after exit.
        run(*twist, 'untwist', 'boot.img', 'result')
        names = user0_names('result')
        assert not names.intersection({b'$$$     SUB', b'AFTER   TXT'}), names
        if name == 'copy':
            run(*twist, 'untwist', 'second.img', 'second.out')
            run(*copy, 'second.out', '0:$$$.SUB', 'saved.sub')
            assert (folder / 'saved.sub').read_bytes() == other
            assert not user0_names('second.out').intersection({b'COPY    $$$', b'COPY    TXT'})
        print(f'PASS {name} failure cancelled only the active batch', flush=True)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as work:
        check(Path(work))
