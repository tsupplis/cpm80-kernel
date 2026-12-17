"""Drive the released CP/M-80 formatter on disposable PCE disk images."""
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

from cpmboot import ROOT, attach_roms, guest


def configure(folder, cylinders, hard=False, second=False, selector=False):
    attach_roms(folder)
    cfg = (ROOT / 'media/cpm80.cfg').read_text().replace('128K', '640K')
    cfg += f'\ndisk {{ drive=128 type="image" file="hard.img" c={cylinders} h=4 s=17 }}\n'
    if second:
        cfg += f'\ndisk {{ drive=129 type="image" file="second.img" c={cylinders} h=4 s=17 }}\n'
    if selector:
        # Put the bundled CP/M-86 kernel on a separate source floppy.
        shutil.copyfile(ROOT / 'media/diskdefs', folder / 'diskdefs')
        subprocess.run([sys.executable, ROOT / 'tools/pack_media.py', '--size', '320',
                        '--boot', ROOT / 'kernel/boot.bin', '--loader', ROOT / 'kernel/loader.bin',
                        'other.img', ROOT / 'media/ref/cpm.sys'], cwd=folder, check=True, timeout=30)
        cfg += 'disk { drive=1 type="auto" file="other.img" }\n'
    if hard:
        cfg = cfg.replace('boot = 0', 'boot = 128')
    else:
        shutil.copyfile(ROOT / 'media/cpm80-320.img', folder / 'boot.img')
        cfg += 'disk { drive=0 type="auto" file="boot.img" }\n'
    (folder / 'test.cfg').write_text(cfg)


def select(c, unit=1):
    c.command('hdmaint')
    c.wait('Enter exits):', at_cursor=True, timeout=6)
    c.command(str(unit))
    return c.wait('Enter Exit:', at_cursor=True, timeout=6)


def create(c, size='', answer='yes'):
    c.command('1')
    c.wait('Enter for maximum):', at_cursor=True, timeout=6)
    c.command(size)
    c.wait('type YES to write:', at_cursor=True, timeout=6)
    c.command(answer)
    c.wait('created and metadata verified.' if answer == 'yes' else 'Cancelled.', prompt=True, timeout=8)


def check_volume(img, index, first, count, shift):
    entry = 446 + index*16
    assert img[510:512] == b'\x55\xaa' and img[entry+4] == 0xdb
    assert struct.unpack_from('<II', img, entry+8) == (first*68, count*68)
    assert img[entry+1:entry+4] == bytes((0, 1 | (first >> 8) << 6, first & 255))
    start = first*68*512
    sector = img[start:start+8192]
    stages = ROOT / 'commands/hdmaint'
    assert sector[:1024] == (stages / 'btlarge.bin').read_bytes()*2
    assert sector[2048:] == (stages / 'ldlarge.bin').read_bytes()
    label = sector[1536:2048]
    assert sum(struct.unpack('<256H', label)) % 65536 == 0
    assert struct.unpack_from('<HHBB', label, 33) == (first, count, 4, 17)
    track, bsh, blm, exm, dsm, drm, bitmap, cks, off = struct.unpack_from('<HBBBHHHHH', label, 41)
    blocks = (count-2)*68*512 // (128 << shift)
    assert (track, bsh, blm, dsm, cks, off) == (68, shift, (1 << shift)-1, blocks-1, 0x8000, (first+1)*4)
    assert exm == (1 if shift == 6 else (1 << (shift - (3 if blocks <= 256 else 4))) - 1)
    entries = 4 << shift
    assert drm+1 == min(1024, ((blocks*(128 << shift)//8192 + entries-1)//entries)*entries)
    assert bitmap.to_bytes(2, 'little') == (65536-(65536 >> ((drm+1)//entries))).to_bytes(2, 'big')
    directory = start + 68*512
    assert img[directory:directory+(drm+1)*32] == b'\xe5'*((drm+1)*32)


def command(c, line, end='A>'):
    c.command(line)
    screen = c.wait(end, at_cursor=True, timeout=15)
    assert 'ERROR' not in screen.upper() and 'NOT FOUND' not in screen.upper(), screen
    return screen


def blank(folder, cylinders, shift, selector=False):
    disk = folder / 'hard.img'
    disk.write_bytes(bytes(cylinders * 68 * 512))
    configure(folder, cylinders, selector=selector)
    with guest(folder) as c:
        c.wait('CP/M-80 V2.2 U0', prompt=True)
        assert 'Blank sector zero' in select(c)
        create(c)
        img = disk.read_bytes()
        count = min(cylinders-1, 64512//68 + 2)
        assert img[446] == 0x80
        check_volume(img, 0, 1, count, shift)
        if selector:
            command(c, 'pip c:cpm86.sys=b:cpm.sys')
            command(c, 'pip c:cpm80.sys=a:cpm.sys')
            command(c, 'pip c:cpm.sys=a:cpmboot.sys')
        else:
            command(c, 'pip c:cpm.sys=a:cpm.sys')
        command(c, 'pip c:hdmaint.com=a:hdmaint.com')
        assert 'CPM      SYS' in command(c, 'dir c:')
    configure(folder, cylinders, hard=True)
    with guest(folder) as c:
        if selector:
            c.wait('Select 1 or 2:', at_cursor=True)
            c.send('key 1')
        screen = c.wait('C>', at_cursor=True, timeout=15)
        assert 'CP/M-80 V2.2 U0' in screen, screen
        if selector:
            assert 'Loading CPM80.SYS' in screen, screen
        before = disk.read_bytes()
        screen = select(c)
        assert 'Read only' in screen and 'Delete' not in screen, screen
        assert 'Replace MBR' not in screen and 'Refresh partition' not in screen
        c.command('7')
        detail = c.wait('Enter returns to menu:', at_cursor=True)
        total = ((count-2)*68 // (1 << (shift-2))) * (1 << (shift-4))
        assert f'Data zones 0-{total-1} ' in detail, detail
        c.command('')
        c.wait('Enter Exit:', at_cursor=True)
        command(c, '3', 'C>')
    assert disk.read_bytes() == before
    if selector:
        with guest(folder) as c:
            c.wait('Select 1 or 2:', at_cursor=True)
            c.send('key 2')
            screen = c.wait('C>', at_cursor=True, timeout=20)
            assert 'Loading CPM86.SYS' in screen and 'Memory (Kb)' in screen, screen
            assert 'HDMAINT' in command(c, 'dir', 'C>')


def mixed(folder):
    # A foreign extent ends partway through cylinder 969, above 16-bit LBA.
    disk = folder / 'hard.img'
    img = bytearray(b'\x95'*(1024*68*512))
    img[:512] = bytes(512)
    img[:440] = b'\x5a'*440
    img[510:512] = b'\x55\xaa'
    struct.pack_into('<8BII', img, 446, 0x80, 1, 1, 0, 6, 0, 0xc1, 201, 17, 969*68+1-17)
    disk.write_bytes(img)
    configure(folder, 1024)
    with guest(folder) as c:
        c.wait('CP/M-80 V2.2 U0', prompt=True)
        assert 'Free from cylinder 970' in select(c)
        create(c, '20', 'no')
        assert disk.read_bytes() == img
        select(c)
        create(c, '20')
        result = disk.read_bytes()
        assert result[:462] == img[:462] and result[462] == 0
        assert result[478:970*68*512] == img[478:970*68*512]
        assert result[990*68*512:] == img[990*68*512:]
        check_volume(result, 1, 970, 20, 4)
        select(c)
        c.command('1')
        c.wait('Label and sector reads verified.', prompt=True, timeout=40)
        assert disk.read_bytes() == result
        for option in ('2', '3'):
            select(c)
            c.command(option)
            c.wait('type YES to write:', at_cursor=True, timeout=6)
            c.command('yes')
            c.wait('Partition table updated and verified.', prompt=True, timeout=6)
            after = disk.read_bytes()
            expected = bytearray(result[:512])
            expected[446] = 0
            expected[462] = 0x80
            if option == '3':
                expected[462:478] = bytes(16)
            assert after[:512] == expected and after[512:] == result[512:]


def adjacent(folder):
    """Two foreign partitions meet partway through a cylinder, in reverse slot order."""
    disk = folder / 'hard.img'
    img = bytearray(32 * 68 * 512)
    img[510:512] = b'\x55\xaa'
    img[17*512:151*512] = b'F' * ((151-17)*512)
    struct.pack_into('<8BII', img, 446, 0, 1, 16, 1, 5, 0, 15, 2, 100, 51)
    struct.pack_into('<8BII', img, 462, 128, 1, 1, 0, 6, 1, 15, 1, 17, 83)
    configure(folder, 32)
    # A single shared sector must still be rejected.
    overlap = bytearray(img)
    overlap[468] = 16
    struct.pack_into('<I', overlap, 474, 84)
    disk.write_bytes(overlap)
    with guest(folder) as c:
        c.wait('CP/M-80 V2.2 U0', prompt=True)
        c.command('hdmaint')
        c.wait('Enter exits):', at_cursor=True)
        c.command('1')
        c.wait('Invalid or unsupported disk layout.', prompt=True)
    assert disk.read_bytes() == overlap
    disk.write_bytes(img)
    with guest(folder) as c:
        c.wait('CP/M-80 V2.2 U0', prompt=True)
        assert 'Free from cylinder 3' in select(c)
        create(c, '15')
        assert 'Refresh partition boot' in select(c)
        command(c, '')
    result = disk.read_bytes()
    assert result[:478] == img[:478] and result[494:3*68*512] == img[494:3*68*512]
    check_volume(result, 2, 3, 15, 4)


def cylinder_zero(folder):
    """Reproduce CP/M-86's LBA 1 start with one boot copy, setup and label."""
    disk = folder / 'hard.img'
    disk.write_bytes(bytes(32 * 68 * 512))
    configure(folder, 32)
    with guest(folder) as c:
        c.wait('CP/M-80 V2.2 U0', prompt=True)
        select(c)
        create(c, '15')
        command(c, 'pip c:cpm.sys=a:cpm.sys')
    img = bytearray(disk.read_bytes())
    # Shift the entire volume one cylinder earlier, leaving LBA 0 intact.
    img[512:15*68*512] = img[69*512:16*68*512]
    struct.pack_into('<8BII', img, 446, 0x80, 0, 2, 0, 0xdb, 3, 17, 14, 1, 15*68-1)
    label = memoryview(img)[1536:2048]
    struct.pack_into('<H', label, 33, 0)
    struct.pack_into('<H', label, 54, 4)
    struct.pack_into('<H', label, 0, -sum(struct.unpack_from('<255H', label, 2)) & 65535)
    img[1024:1536] = b'S'*512
    for chs, lba in ((1, 1), (2, 2)):
        bad = bytearray(img)
        bad[448] = chs
        struct.pack_into('<II', bad, 454, lba, 15*68-lba)
        disk.write_bytes(bad)
        with guest(folder) as c:
            c.wait('CP/M-80 V2.2 U0', prompt=True)
            c.command('hdmaint')
            c.wait('Enter exits):', at_cursor=True)
            c.command('1')
            c.wait('Invalid or unsupported disk layout.', prompt=True)
            c.command('dir c:')
            c.wait('Bdos Err On C: Select', timeout=6)
        assert disk.read_bytes() == bad
    stale = bytearray(img)
    stale[512:1024] = b'B'*512
    stale[2048:8192] = b'L'*6144
    disk.write_bytes(stale)
    with guest(folder) as c:
        c.wait('CP/M-80 V2.2 U0', prompt=True)
        select(c)
        c.command('4')
        approve(c, 'Partition boot and loader verified.')
        assert disk.read_bytes() == img
        assert 'CPM      SYS' in command(c, 'dir c:')
    configure(folder, 32, hard=True)
    with guest(folder) as c:
        assert 'CP/M-80 V2.2 U0' in c.wait('C>', at_cursor=True)
    assert disk.read_bytes() == img


def second_drive(folder):
    disk = folder / 'hard.img'
    second = folder / 'second.img'
    bad = bytearray(32 * 68 * 512)
    bad[510:512] = b'\x55\xaa'
    struct.pack_into('<B3xII', bad, 450, 6, 68, 0xfffffffe)
    disk.write_bytes(bad)
    second.write_bytes(bytes(len(bad)))
    configure(folder, 32, second=True)
    with guest(folder) as c:
        c.wait('CP/M-80 V2.2 U0', prompt=True)
        c.command('hdmaint')
        c.wait('Enter exits):', at_cursor=True)
        c.command('1')
        c.wait('Invalid or unsupported disk layout.', prompt=True)
        assert 'Disk 2 ' in select(c, 2)
        create(c, '15')
        check_volume(second.read_bytes(), 0, 1, 15, 4)
        command(c, 'pip d:cpm.sys=a:cpm.sys')
        assert 'CPM      SYS' in command(c, 'dir d:')
    assert disk.read_bytes() == bad

    # A filesystem boot sector can also end in 55 AA.
    bad[446:510] = bytes(64)
    bad[:3] = b'\xeb\x3c\x90'
    disk.write_bytes(bad)
    damaged = bytearray(second.read_bytes())
    damaged[(68+3)*512] ^= 1
    second.write_bytes(damaged)
    with guest(folder) as c:
        c.wait('CP/M-80 V2.2 U0', prompt=True)
        c.command('hdmaint')
        c.wait('Enter exits):', at_cursor=True)
        c.command('1')
        c.wait('Invalid or unsupported disk layout.', prompt=True)
        select(c, 2)
        c.command('2')
        c.wait('Invalid or unreadable CP/M label.', prompt=True)
    assert disk.read_bytes() == bad and second.read_bytes() == damaged


def label_checks(folder):
    """Checksum-correct labels must satisfy the same rules as SELDSK."""
    disk = folder / 'hard.img'
    disk.write_bytes(bytes(32 * 68 * 512))
    configure(folder, 32)
    with guest(folder) as c:
        c.wait('CP/M-80 V2.2 U0', prompt=True)
        select(c)
        create(c, '15')
    original = disk.read_bytes()
    for field, offset, value in (('directory reservation', 50, 0), ('cylinder count', 35, 14)):
        image = bytearray(original)
        image[446] = 0  # Activate would visibly change the MBR.
        label = memoryview(image)[71*512:72*512]
        label[offset] = value
        struct.pack_into('<H', label, 0, -sum(struct.unpack_from('<255H', label, 2)) & 65535)
        assert not sum(struct.unpack('<256H', label)) % 65536
        disk.write_bytes(image)
        with guest(folder) as c:
            c.wait('CP/M-80 V2.2 U0', prompt=True)
            for option in ('1', '2', '4', '5', '6', '7'):
                select(c)
                c.command(option)
                screen = c.wait('Invalid or unreadable CP/M label.', prompt=True, timeout=6)
                rows = [r.rstrip() for r in screen.splitlines()[:24] if r.strip()]
                assert rows[-2:] == ['Invalid or unreadable CP/M label.', 'A>'], screen
            c.command('dir c:')
            c.wait('Bdos Err On C: Select', timeout=6)
        assert disk.read_bytes() == image, field
        print(f'PASS maintenance actions and SELDSK reject invalid {field}', flush=True)


def cached_drive(folder):
    """Check that raw writes invalidate only the matching mounted drive."""
    configure(folder, 32, second=True)
    disks = [folder / 'hard.img', folder / 'second.img']
    for path in disks:
        path.write_bytes(bytes(32 * 68 * 512))
    with guest(folder) as c:
        c.wait('CP/M-80 V2.2 U0', prompt=True)
        for unit, size in ((1, '15'), (2, '18')):
            select(c, unit)
            create(c, size)
    for path, marker in zip(disks, b'CD'):
        with path.open('r+b') as image:
            image.seek(2*68*512)
            image.write(bytes([marker]))

    def run(*args):
        subprocess.run(args, cwd=folder, check=True, timeout=15, stdout=subprocess.PIPE)

    shutil.copyfile(ROOT / 'tests/hdcheck.asm', folder / 'hdcheck.asm')
    shutil.copyfile(ROOT / 'media/diskdefs', folder / 'diskdefs')
    run('tnylpo', '-n', ROOT / 'dev/mac80.com', 'hdcheck')
    run('pcdev_hexcom', 'hdcheck')
    twist = ROOT / 'tools/pack_floppy_order.py'
    run(sys.executable, twist, 'untwist', 'boot.img', 'logical.img')
    run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', 'hdcheck.com', '0:HDCHECK.COM')
    run(sys.executable, twist, 'twist', 'logical.img', 'boot.img')
    with guest(folder) as c:
        c.wait('CP/M-80 V2.2 U0', prompt=True)
        c.command('hdcheck')
        c.wait('LABELS>', at_cursor=True, timeout=6)
        for path in disks:
            with path.open('r+b') as image:
                image.seek(71*512+50)
                image.write(bytes(1))
        c.send('key x')
        screen = c.wait('HD CHECK', prompt=True, timeout=6)
        assert 'HD CHECK OK' in screen, screen
    for unit, path in enumerate(disks, 0x80):
        sector = 31 * 68 * 512
        assert path.read_bytes()[sector:sector+512] == bytes([unit]) + bytes(511)


def approve(c, marker, answer='yes', timeout=10):
    c.wait('type YES to write:', at_cursor=True, timeout=6)
    c.command(answer)
    screen = c.wait(marker, prompt=True, timeout=timeout)
    lines = [r.rstrip() for r in screen.splitlines()[:24] if r.strip()]
    assert marker in lines[-2] and lines[-1] == 'A>', screen
    return screen


def refresh(folder):
    """Update an occupied disk. Compare every byte, including setup and foreign data."""
    disk = folder / 'hard.img'
    disk.write_bytes(bytes(32 * 68 * 512))
    configure(folder, 32)
    with guest(folder) as c:
        c.wait('CP/M-80 V2.2 U0', prompt=True)
        select(c)
        c.send('key F1')
        c.wait('Enter for maximum):', at_cursor=True)
        c.command('15')
        c.wait('type YES to write:', at_cursor=True)
        c.command('yes')
        c.wait('created and metadata verified.', prompt=True)
        command(c, 'pip c:cpm.sys=a:cpm.sys')
        command(c, 'pip c:hdmaint.com=a:hdmaint.com')
    original = disk.read_bytes()
    start = 68*512
    old = bytearray(original)
    old[:446] = b'X'*440 + b'DISKID'
    old[start:start+1024] = b'B'*1024
    old[start+1024:start+1536] = b'S'*512
    old[start+2048:start+8192] = b'L'*6144
    struct.pack_into('<8BII', old, 462, 0, 0, 1, 20, 6, 3, 17, 24, 20*68, 5*68)
    old[20*start:25*start] = b'F'*(5*start)
    disk.write_bytes(old)
    with guest(folder) as c:
        c.wait('CP/M-80 V2.2 U0', prompt=True)
        assert 'Refresh partition boot' in select(c)
        c.send('key F7')
        s = c.wait('Enter returns to menu:', at_cursor=True, timeout=6)
        assert 'Data zones 0-220' in s, s
        c.command('')
        c.wait('Enter Exit:', at_cursor=True)
        c.send('key F4')
        approve(c, 'Cancelled.', 'no')
        assert disk.read_bytes() == old
        select(c)
        c.command('5')
        approve(c, 'Cancelled.', 'no')
        assert disk.read_bytes() == old
        select(c)
        c.command('4')
        approve(c, 'Partition boot and loader verified.')
        old[start:start+1024] = original[start:start+1024]
        old[start+2048:start+8192] = original[start+2048:start+8192]
        assert disk.read_bytes() == old
        select(c)
        c.command('5')
        approve(c, 'MBR bootstrap replaced and verified.')
        old[:440] = original[:440]
        assert disk.read_bytes() == old
        select(c)
        c.command('8')
        c.wait('Active primary slot (1-4):', at_cursor=True)
        c.command('2')
        approve(c, 'Partition table updated and verified.')
        old[446], old[462] = 0, 128
        assert disk.read_bytes() == old
        select(c)
        c.command('2')
        approve(c, 'Partition table updated and verified.')
        old[446], old[462] = 128, 0
        assert disk.read_bytes() == old
        # The first directory zone and first CPM.SYS zone are live.
        directory = 2*start
        assert old[directory+1:directory+12] == b'CPM     SYS'
        filezone = old[directory+16]
        assert filezone > 0
        for index, zone in enumerate((0, filezone)):
            select(c)
            c.command('6')
            c.wait('Enter cancels):', at_cursor=True)
            c.command(str(zone))
            approve(c, 'Zone copied and replacement map verified.')
            label = memoryview(old)[start+1536:start+2048]
            last = struct.unpack_from('<H', label, 70)[0]
            assert last == 237
            src = directory + zone*2048
            dest = directory + (last-index)*2048
            old[dest:dest+2048] = old[src:src+2048]
            struct.pack_into('<H', label, 68, index+1)
            struct.pack_into('<H', label, 72+index*2, zone)
            struct.pack_into('<H', label, 0, -sum(struct.unpack_from('<255H', label, 2)) & 65535)
            assert disk.read_bytes() == old
        select(c)
        c.command('7')
        details = c.wait('Enter returns to menu:', at_cursor=True)
        assert '->  237' in details and '->  236' in details, details
        c.command('')
        c.wait('Enter Exit:', at_cursor=True)
        c.command('6')
        c.wait('Enter cancels):', at_cursor=True)
        c.command('0')
        approve(c, 'Invalid or already mapped zone.')
        assert disk.read_bytes() == old
    # Invalidate the old copies so the boot loader and BIOS must both translate.
    for zone in (0, filezone):
        pos = directory + zone*2048
        old[pos:pos+2048] = bytes(2048)
    disk.write_bytes(old)
    configure(folder, 32, hard=True)
    with guest(folder) as c:
        screen = c.wait('C>', at_cursor=True)
        assert 'CP/M-80 V2.2 U0' in screen, screen
        assert 'HDMAINT' in command(c, 'dir', 'C>')
        assert 'Read only' in select(c)
        command(c, '4', 'C>')
    assert disk.read_bytes() == old


def surface(folder):
    disk = folder / 'hard.img'
    original = bytes(512) + b'X'*(32*68*512-512)
    disk.write_bytes(original)
    configure(folder, 32)
    with guest(folder) as c:
        c.wait('CP/M-80 V2.2 U0', prompt=True)
        select(c)
        c.command('3')
        c.wait('Enter for suggested):', at_cursor=True)
        c.command('8')
        c.wait('Enter Exit:', at_cursor=True)
        c.command('2')
        c.wait('Enter for maximum):', at_cursor=True)
        c.command('10')
        c.wait('type YES to write:', at_cursor=True)
        c.command('yes')
        s = c.wait('created and metadata verified.', prompt=True, timeout=60)
        assert 'Spare zones consumed: 0' in s, s
    img = disk.read_bytes()
    check_volume(img, 0, 8, 10, 4)
    spc = 68*512
    assert img[512:8*spc] == original[512:8*spc]
    assert img[9*spc:17*spc] == b'\xe5'*(8*spc)
    assert img[17*spc:] == original[17*spc:]


def failure_cases(folder):
    """Diagnostic build with a one-shot failure on real, disposable disk writes."""
    disk = folder / 'hard.img'
    disk.write_bytes(bytes(32 * 68 * 512))
    configure(folder, 32)
    source = ROOT / 'commands/hdmaint'

    def run(*args):
        subprocess.run(args, cwd=folder, check=True, timeout=30, stdout=subprocess.PIPE)

    # Keep the real transfer code. Route VOLUME through the diagnostic
    # adapter in this isolated build only. The released command stays on A.
    for name in ('Makefile', 'hdmain.obj', 'part.obj', 'hdio.obj', 'hdboot.obj'):
        shutil.copyfile(source / name, folder / name)
    shutil.copyfile(ROOT / 'tests/hdfail.asm', folder / 'hdfail.asm')
    code = (source / 'volume.plm').read_bytes()
    assert b'hdcall: procedure' in code
    (folder / 'volume.plm').write_bytes(code.replace(b'hdcall', b'testio'))
    run('make', 'volume.obj', 'hdfail.obj')
    run('isis', ':F3:link', 'hdmain.obj,part.obj,volume.obj,hdfail.obj,hdio.obj,hdboot.obj,:F3:plm80.lib',
        'to', 'fault.mod')
    run('isis', ':F3:locate', 'fault.mod', 'to', 'fault.abs', 'code(0100h)', 'stacksize(512)')
    run('isis', ':F3:objhex', 'fault.abs', 'to', 'fault.hex')
    run('pcdev_hexcom', 'fault')
    shutil.copyfile(ROOT / 'media/diskdefs', folder / 'diskdefs')
    twist = ROOT / 'tools/pack_floppy_order.py'
    run(sys.executable, twist, 'untwist', 'boot.img', 'logical.img')
    run('cpmcp', '-T', 'raw', '-f', 'cpm86-320', 'logical.img', 'fault.com', '0:FAULT.COM')
    run(sys.executable, twist, 'twist', 'logical.img', 'boot.img')

    def start(c):
        c.wait('CP/M-80 V2.2 U0', prompt=True)
        c.command('fault')
        c.wait('Enter exits):', at_cursor=True)
        c.command('1')
        c.wait('Enter Exit:', at_cursor=True)

    with guest(folder) as c:
        start(c)
        c.command('2')
        c.wait('Enter for maximum):', at_cursor=True)
        c.command('10')
        c.wait('type YES to write:', at_cursor=True)
        c.command('yes')
        s = c.wait('created and metadata verified.', prompt=True, timeout=60)
        assert 'Spare zones consumed: 2' in s, s
        img = disk.read_bytes()
        label = img[71*512:72*512]
        assert sum(struct.unpack('<256H', label)) % 65536 == 0
        assert struct.unpack_from('<4H', label, 68) == (2, 152, 65535, 0)
        spare = (2*68+151*4)*512
        assert img[spare:spare+2048] == b'\xe5'*2048
        command(c, 'pip c:cpm.sys=a:cpm.sys')
    old = bytearray(disk.read_bytes())
    # Remove the directory contents at their original location. The
    # remapped directory must still work on a fresh hard disk boot.
    old[136*512:140*512] = bytes(2048)
    disk.write_bytes(old)
    configure(folder, 32, hard=True)
    with guest(folder) as c:
        assert 'CP/M-80 V2.2 U0' in c.wait('C>', at_cursor=True)
    old[72*512:84*512] = b'Z'*6144
    disk.write_bytes(old)
    cfg = (folder / 'test.cfg').read_text().replace('boot = 128', 'boot = 0')
    (folder / 'test.cfg').write_text(cfg+'\ndisk { drive=0 type="auto" file="boot.img" }\n')
    with guest(folder) as c:
        start(c)
        c.command('4')
        approve(c, 'Disk or verification error at cylinder 1, sector offset 8.')
    assert disk.read_bytes() == old

    # A different bootstrap ensures that skipping restoration is detectable.
    old[:440] = b'M'*440
    disk.write_bytes(old)
    with guest(folder) as c:
        start(c)
        c.command('5')
        approve(c, 'Disk or verification error at cylinder 0, sector offset 0.')
    assert disk.read_bytes() == old, 'failed MBR update was not rolled back'

    # Activation uses the partition-table path, independent of F5.
    old[446] = 0
    disk.write_bytes(old)
    with guest(folder) as c:
        start(c)
        c.command('2')
        approve(c, 'Disk or verification error at cylinder 0, sector offset 0.')
    assert disk.read_bytes() == old, 'failed activation changed the active flag'

    # The source stays live until the label is published. Only the unused
    # spare may change when publication fails after a successful copy.
    src = (2*68+4)*512
    dest = (2*68+150*4)*512
    assert old[dest:dest+2048] != old[src:src+2048]
    with guest(folder) as c:
        start(c)
        c.command('6')
        c.wait('Enter cancels):', at_cursor=True)
        c.command('1')
        approve(c, 'Disk or verification error at cylinder 1, sector offset 3.')
    old[dest:dest+2048] = old[src:src+2048]
    assert disk.read_bytes() == old, 'failed relocation changed more than the unused spare'


def guarded(folder):
    disk = folder / 'hard.img'
    disk.write_bytes(bytes(32 * 68 * 512))
    configure(folder, 32)
    with guest(folder) as c:
        c.wait('CP/M-80 V2.2 U0', prompt=True)
        select(c)
        create(c, '15')
    original = bytearray(disk.read_bytes())
    original[72*512:84*512] = b'Z'*6144
    original[:440] = b'X'*440
    for option in ('4', '5', '6'):
        disk.write_bytes(original)
        with guest(folder) as c:
            c.wait('CP/M-80 V2.2 U0', prompt=True)
            select(c)
            c.command(option)
            if option == '6':
                c.wait('Enter cancels):', at_cursor=True)
                c.command('1')
            c.wait('type YES to write:', at_cursor=True)
            with disk.open('r+b') as image:
                image.seek(440)
                image.write(b'NEWID!')
            changed = disk.read_bytes()
            approve(c, 'Disk or verification error at cylinder 0, sector offset 0.')
        assert disk.read_bytes() == changed, option
    # A checksum-correct legacy label may have no additional spares.
    label = memoryview(original)[71*512:72*512]
    struct.pack_into('<H', label, 66, 0)
    struct.pack_into('<H', label, 0, -sum(struct.unpack_from('<255H', label, 2)) & 65535)
    disk.write_bytes(original)
    with guest(folder) as c:
        c.wait('CP/M-80 V2.2 U0', prompt=True)
        select(c)
        c.command('6')
        c.wait('Enter cancels):', at_cursor=True)
        c.command('1')
        approve(c, 'No usable spare zone.')
    assert disk.read_bytes() == original


if __name__ == '__main__':
    for test, name in ((refresh, 'boot renewal, independent MBR, active slot, map and cold boot'),
                       (cylinder_zero, 'cylinder-zero boot refresh, mount, cold boot and invalid starts'),
                       (adjacent, 'adjacent foreign partitions and one-sector overlap rejection'),
                       (surface, 'custom placement and surface test within selected bounds'),
                       (guarded, 'changed MBR and exhausted spare refusal'),
                       (failure_cases, 'diagnostic bad zone, failed spare, loader, MBR, activation and label rollback')):
        with tempfile.TemporaryDirectory() as work:
            test(Path(work))
        print('PASS ' + name, flush=True)
    for cylinders, shift, menu in ((32, 4, False), (256, 5, True), (1024, 6, False)):
        with tempfile.TemporaryDirectory() as work:
            blank(Path(work), cylinders, shift, menu)
        print(f'PASS create, mount, PIP, cold boot, read-only guard ({128 << shift} byte blocks)', flush=True)
    with tempfile.TemporaryDirectory() as work:
        mixed(Path(work))
    print('PASS foreign partition, cancel, create, verify, activate and delete', flush=True)
    with tempfile.TemporaryDirectory() as work:
        second_drive(Path(work))
    print('PASS invalid MBR rejection, second drive isolation and label checksum rejection', flush=True)
    with tempfile.TemporaryDirectory() as work:
        label_checks(Path(work))
    with tempfile.TemporaryDirectory() as work:
        cached_drive(Path(work))
    print('PASS fresh label reads and mounted drive isolation', flush=True)
