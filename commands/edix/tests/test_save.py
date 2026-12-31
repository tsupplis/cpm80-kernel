"""Check EDIX saves around scratch and backup files with TNYLPO.

The PC guest in test_edix.py covers read-only files and disks."""
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parents[1]
SAVE, QUIT = b'\x13', b'\x11'


def session(files, keys):
    """Edit TEST.TXT beside the given files. Return the trace and the text of every file."""
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        for name, text in files.items():
            (folder / name).write_bytes(text + b'\x1a')
        out = subprocess.run(['tnylpo', '-b', HERE / 'edix.com', 'test.txt'], cwd=folder, input=keys,
                             capture_output=True, timeout=10, check=True).stdout
        return out, {path.name: path.read_bytes().split(b'\x1a')[0] for path in folder.iterdir()}


# ED and other programs leave a .BAK. It belongs to the user and must neither
# block the save nor change. Leftover scratch files are replaced.
for extra, kept in [({}, {}), ({'test.bak': b'older'}, {'test.bak': b'older'}),
                    ({'test.$$$': b'junk'}, {}), ({'test.$$b': b'junk'}, {})]:
    out, files = session({'test.txt': b'abc', **extra}, b'z' + SAVE + QUIT)
    assert b'Saved' in out and files == {'test.txt': b'zabc', **kept}, (extra, files)
print('PASS EDIX saves beside backup and leftover scratch files')

# Without the document, .$$B can hold the only copy of an interrupted save.
out, files = session({'test.$$b': b'original'}, b'z' + SAVE + QUIT)
assert files == {'test.txt': b'z', 'test.$$b': b'original'}, files
print('PASS EDIX keeps the old text after an interrupted save')

out, files = session({'test.txt': b'abc'}, SAVE + QUIT)
assert b'No changes' in out and files == {'test.txt': b'abc'}
out, files = session({}, SAVE + QUIT)
assert b'Saved' in out and files == {'test.txt': b''}
out, files = session({'test.txt': b'abc'}, b'1' + SAVE + b'2' + SAVE + QUIT)
assert files == {'test.txt': b'12abc'}
print('PASS EDIX unchanged, new and repeated saves')

# The status returns to the key summary with the next edit.
out, _ = session({'test.txt': b'abc'}, b'z' + SAVE + b'y\0' + QUIT * 2)
assert b'Ctrl-L help' in out.split(b'Saved')[1]
out, _ = session({'test.txt': b'abc'}, b'z' + QUIT + b'\x1bC\0' + QUIT * 2)
assert b'Ctrl-L help' in out.split(b'Unsaved edits')[1]
print('PASS EDIX status messages end with the next edit')
