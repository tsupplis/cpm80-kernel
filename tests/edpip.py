"""Run CP/M-80 ED and PIP on disposable files under TNYLPO."""
from pathlib import Path
import subprocess
import tempfile

COMMANDS = Path(__file__).resolve().parents[1] / 'commands'


def check(folder):
    def run(name, tail, keys=b''):
        subprocess.run(['tnylpo', '-b', COMMANDS / name / (name + '.com'), tail],
                       cwd=folder, input=keys, check=True, timeout=10)

    # Equal-length start and quit strings must be matched independently.
    (folder / 'text.txt').write_bytes(b'BEFORE ONE 222 TWO AFTER\r\n\x1a')
    run('pip', 'part.txt=text.txt[sONE\x1aqTWO\x1a]')
    assert (folder / 'part.txt').read_bytes() == b'ONE 222 TWO\r\n'.ljust(128, b'\x1a')
    print('PASS PIP start and quit with equal-length strings')

    # U forces character processing instead of a direct record copy.
    (folder / 'obj.dat').write_bytes(b'abc\x1axyz'.ljust(128, b'.'))
    run('pip', 'copy.dat=obj.dat[ou]')
    assert (folder / 'copy.dat').read_bytes() == b'ABC\x1aXYZ'.ljust(128, b'.')
    print('PASS PIP object transfer past Ctrl-Z')

    original = b'ONE\r\nTWO\r\nTHREE\r\nFOUR\r\n'.ljust(128, b'\x1a')
    (folder / 'edit.txt').write_bytes(original)
    # Delete one line in each direction and traverse the remaining text.
    run('ed', 'edit.txt', b'#A\nB\n2L\n-K\nK\nB\n-B\nB\nE\n')
    assert (folder / 'edit.txt').read_bytes() == b'ONE\r\nFOUR\r\n'.ljust(128, b'\x1a')
    assert (folder / 'edit.bak').read_bytes() == original
    print('PASS ED bidirectional movement, deletion and backup')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as work:
        check(Path(work))
