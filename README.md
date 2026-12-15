# CP/M-80 2.2 for the IBM PC Compatible with a NEC V20/V30

Releases include ready-to-boot disk images. The distribution builds from source. Deep code reviews and bug fixing has been performed.

**This project is an add-on to CP/M-86 for IBM PCs with a NEC V20/V30 but can also be used as a fully autonomous CP/M-80.**

Command-line editing with recall and EDIX, a full-screen text editor, command search in user 0, make this venerable system easier to use every day, whether you’re correcting a command or revising a program.

The OS floppies boot the standalone CP/M-80 kernel by default. The release includes CP/M-80 and its optional 8086 boot selector. It can overlay a deployment of [CP/M-816](https://github.com/tsupplis/cpm86-kernel) on hard drive or floppy. CP/M-816 should also run all 8080 CP/M 2.2 applications. Both systems offer **ultra fast** Z80 emulation through `RUNZ80.COM` on CP/M-80 and `RUNZ80.CMD` on CP/M-816. So the CP/M-80 boot is essentially a system integration and OS regression system.

CP/M-80 reads and writes all the disk formats of CP/M-86 and can create floppies but rely on CP/M-86 to manage hard disks. A simplified hard drive maintenance tool will be added to CP/M-80 to have full autonomy.

The CCP runs 8080 programs directly in the V20/V30’s hardware 8080 mode.
For Z80 software such as Turbo Pascal, type `RUNZ80 TURBO` at the same prompt. A .ZPM extension can be used for removing ambiguity beetween Z80 and 8080 program. The resident Z80 interpreter shares the installed CP/M 2.2 BDOS, PC console, disks and 58.25 KiB transient program area with 8080 programs.

<p align="center">
<img src="./images/cpm80.png" alt="CP/M-80 2.2 running on the NEC V20" width="48%">
<img src="./images/cpmboot.png" alt="Dual Boot CP/M-80 and CP/M-86" width="48%">
<br><sub>CP/M-80 2.2 on the NEC V20 &nbsp;·&nbsp; Dual Boot CP/M-80/86</sub>
</p>
<p align="center">
<img src="./images/asm.png" alt="Digital Research MAC Assembler" width="48%">
<img src="./images/mbasic80.png" alt="Microsoft BASIC-80 running under CP/M-80" width="48%">
<br><sub>Digital Research MAC Assembler &nbsp;·&nbsp; Microsoft BASIC-80</sub>
</p>
<p align="center">
<img src="./images/edix.png" alt="Edix editor" width="48%">
<img src="./images/turbo.png" alt="Turbo Pascal 3.0" width="48%">
<br><sub>Edix editor &nbsp;·&nbsp; Turbo Pascal 3.0</sub>
</p>

[Build instructions and regression checks](BUILD.md)

[CP/M 2.2 patch notes](patches.md)

## Memory requirements

| Edition | Conventional RAM | Application memory | Per-process limit |
| --- | --- | --- | --- |
| CP/M-80 on V20/V30 | 80 KiB minimum | 58.25 KiB TPA | 58.25 KiB |
| RUNZ80 | 84 KiB minimum | Same TPA | 58.25 KiB |

## Boot

All three configurations use the same CP/M-86 boot sector and loader. The
loader searches for `cpm.sys` across user areas 0–15. Install a single
copy in user 0 to keep the boot choice unambiguous. The selector searches
user 0 for its kernels. Use a copy of the OS floppy when changing configurations.

| Configuration | Install as `cpm.sys` | Other system files in user 0 |
| --- | --- | --- |
| Dedicated CP/M-86 | A byte-for-byte copy of **your own** CP/M-86 `cpm.sys` | None required |
| Dedicated CP/M-80 (shipped default) | A byte-for-byte copy of this project's `kernel/cpm80.sys` | None required |
| CP/M-Boot selector | A byte-for-byte copy of this project's `cpmboot.sys` | Copy this project's kernel as `cpm80.sys` and **your own unchanged CP/M-86 kernel** as `cpm86.sys`, or a CCP/M-86 kernel as `ccpm86.sys` |

The selector takes either `ccpm86.sys` or `cpm86.sys` as its CP/M-86 system.
If both exist, `ccpm86.sys` is used.

With both kernels installed, the selector offers **1 for CP/M-80** and
**2 for CP/M-86** (or CCP/M-86). Without a key press it starts CP/M-86 after three seconds.
With one installed it starts that kernel automatically.
With none installed it reports that it cannot find the system files, waits for
a key and reboots. Each kernel starts in
native x86 mode. CP/M-80 then enters V20 8080 mode.

On a cold boot of CP/M-80, if `profile.sub` exists on the boot drive in the
boot user area, the CCP runs `submit profile.sub` before the first prompt.
A pending `$$$.sub` batch takes precedence. Warm boots never run it.

The loader enters the CMD code group at offset 2500h in x86 mode. The CP/M-80 startup in `kernel/cpm80.a86` owns the V20 transition and a 64 KiB 8080 address space. The 8080 BIOS in `kernel/v20bios.asm` calls native console and disk services. The console reserves 24 rows for programs and the last row for the bright-yellow status text (`CP/M-80 V2.2 U0` at startup). The number after U identifies the active CP/M user area. It implements the CP/M-86 VT52 cursor, erase, scroll, attribute and function-key controls.

### Z80 programs

```text
RUNZ80 [d:]program[.ZPM|.COM] [arguments]
```

Use `.zpm` to distinguish a Z80 program from a `.com` with the same base name.
At the CCP prompt, `RUNZ80 B:MYPROG ARG` tries `b:myprog.zpm` first and falls
back to `b:myprog.com` if absent. An explicit extension, as in
`RUNZ80 B:MYPROG.COM ARG`, selects only that file. Ordinary COM
commands still run in hardware 8080 mode. `VER80` reports `Machine (8080)`;
`RUNZ80 VER80` reports `Machine (Z80)`.

RUNZ80 loads up to 56 KiB (448 records) at 0100h through E0FFh. An empty
or oversized file produces `RUNZ80: bad load.` and returns to the CCP.
Once loaded, the program can reuse the CCP slot for a total of 58.25 KiB
of TPA. The interpreter and its registers reside outside the 64 KiB CP/M
bank. The guest uses the installed 8080 BDOS and CBIOS. Warm boot
restores the CCP and returns to hardware 8080 mode. Z80 port reads
return FFh, writes are ignored, and hardware interrupts are not emulated.

### Command-line editing

The V20 PC console uses the CP/M-86 EXP editing keys at the CCP prompt and
in applications that use BDOS function 10, including HELP80.

| Key | Action |
| --- | --- |
| Left / Ctrl-A; Right / Ctrl-F | Move left; move right |
| Home; End; Ctrl-B | Beginning; end; toggle beginning/end |
| Backspace / Rubout; Delete / Ctrl-G | Delete left; delete at cursor |
| Ctrl-K; Ctrl-X | Delete to end; delete to beginning |
| Up / Ctrl-W | Recall when empty; otherwise move to end |
| Ctrl-U; Ctrl-R; Ctrl-E | Clear; retype; continue on a new row |
| Ctrl-P | Toggle printer echo |
| Ctrl-C at the CCP prompt | Discard the current command and warm boot immediately |

The CCP prompt accepts up to 127 characters. At the limit, editing keys still work and Return submits the command.

Recall keeps the last nonempty line, up to 127 characters, and respects
each application's input buffer size. A blank line or Ctrl-U preserves
the previous entry. Raw keyboard input keeps its VT52 and function-key
mappings. With wrapping disabled or a video escape sequence pending,
function 10 uses the original CP/M 2.2 input routine.

## Tools

Original binaries used for build checks are in `base/`. The OS disk carries the runnable commands below, except the MOVCPM and SYSGEN build references. The development disk also carries the binary-only tools listed under Distribution.

Some of the tools of CP/M-80 have been renamed to coexist properly with CP/M-86 (ddt80, asm80, help80, ver80) when they need to be used in parallel with their x86 counterpart.

| Tool | Binary (`base/`) | Source (`commands/`) |
| --- | --- | --- |
| `asm80` | Original | CP/M 2.2 assembler with the DRI phase-error fix |
| `ddt80` | Original | CP/M 2.2 debugger and relocator |
| `dform` | — | Floppy formatter backported from [CP/M-86 dform](https://github.com/tsupplis/cpm86-kernel/tree/main/commands/dform), with boot-track installation and read-back verification |
| `dump` | Original | CP/M 2.2 hexadecimal file dump |
| `ed` | Original | CP/M 2.2 PL/M editor with its assembly move routine |
| [`edix`](commands/edix/edix.plm) | — | Full-screen PL/M text editor. Run `EDIX filename`, Ctrl-S to save, Ctrl-Q to quit. Lines wrap at column 80. Up and Down move by display row, Home and End by file line. Ctrl-B marks text for Ctrl-C (copy), Ctrl-X (cut) and Ctrl-V (paste). |
| `help80` | — | CP/M 2.2 PL/M command help reader |
| `help80.hlp` | — | Built from `help80/help.dat` with topics for the OS and development commands |
| `hexcom` | — | Digital Research HEXCOM 3.0, assembled for CP/M-80 |
| `load` | Original | CP/M 2.2 Intel HEX to COM loader |
| [`more`](commands/more/more.plm) | — | Pages a text file. `MORE filename`; Q or Ctrl-C quits, any other key continues. |
| `movcpm` | Original | Builds the CPMOVE relocator component |
| `pip` | Original | CP/M 2.2 PL/M file transfer utility with DRI fixes |
| [`runz80`](commands/runz80/runz80.asm) | — | Runs a Z80 program with the resident interpreter. A bare name tries `.zpm` then `.com` on the selected drive. Pass guest arguments after the program name. Requires 84 KiB RAM. |
| `stat` | Original | CP/M 2.2 PL/M disk and file status utility |
| `submit` | Original | CP/M 2.2 PL/M batch processor. The CCP keeps the queue on its original drive and in its original user area across warm boots. `USER` changes the user for subsequent commands. |
| `sysgen` | Original | CP/M 2.2 system-track installer |
| `cls` | — | Clears the console screen and homes the cursor with ESC E |
| `ver80` | — | 8080 assembly utility reporting BDOS version, machine type, BDOS and BIOS addresses, and TPA size |
| `xsub` | Original | CP/M 2.2 resident input extension for SUBMIT |

The CCP implements `DIR`, `ERA`, `REN`, `SAVE`, `TYPE`, and `USER` directly.

## Distribution and visual boot

The distribution is supplied as `disks.zip`. Each OS disk contains the standalone system as `cpm.sys`, the optional selector as `cpmboot.sys`, the command utilities including EDIX, DDT80, `dform.com`, `runz80.com`, `ver80.com`, and the CP/M 2.2 help reader. Run `HELP80` for the topic index or `HELP80 USER` for a command. Keep `help80.hlp` on the current drive. The development disk also carries `cpmboot.sys` as a spare selector. Its tools include ASM80, MAC80, RMAC80, LINK80, LIB80, the SID80 debugger (SID 1.4), the BASIC tools and runtime libraries, ED, PIP and SUBMIT. Both disks include ASM80 and Digital Research’s HEXCOM 3.0. At the CP/M prompt, `HEXCOM NAME` converts `name.hex` to `name.com`.

| Capacity | OS disk (A) | Development disk (B) |
| --- | --- | --- |
| 320 KiB | `cpm80-320.img` | `cpm80-320-dev.img` |
| 720 KiB | `cpm80-720.img` | `cpm80-720-dev.img` |
| 1440 KiB | `cpm80-1440.img` | `cpm80-1440-dev.img` |

For a visual boot in PCE, run `./media/cpm80 320` from the repository root. Substitute `720` or `1440` for the other pairs. The launcher uses `media/cpm80.cfg`. Supply the PCE IBM PC/XT and VGA ROMs in `media/rom/` or set `PCE_ROM_DIR` to their directory. At the prompt, `VER80` shows the BDOS version, machine family, BDOS and BIOS addresses, and TPA size.

## Disk support

The floppy BIOS reads one side of a track at a time when there is room between the kernel and the 8080 memory bank. At the 80 KiB minimum it caches one 512-byte sector. If a track read fails, it retries the sector the program requested. Writes reach the disk before the BIOS returns.

The OS and development floppies use CP/M-86 filesystem layouts. `DFORM B:` formats and verifies a 320 KiB disk. Use `DFORM B: [720]` or `DFORM B: [1440]` for matching 3½-inch media and drives. It accepts drives A and B only. The new disk has the boot sector and loader. Copy the intended system file to it as `cpm.sys` to make it bootable.

CP/M-80 can read and write hard-disk data volumes shared with `cpm86-kernel`. To prepare a new hard disk, boot CP/M-86 and use its HDMAINT utility (`hdmaint.cmd`) to create and initialize the volume. CP/M-80 supports Digital Research partitions (MBR type DBh) with a CP/M-86 disk label on up to two hard drives. Each volume can be up to 31.5 MiB, matching the maintained HDMAINT large volumes with 8 KiB blocks. Its BDOS carries a 24-bit record address for this; individual files keep the CP/M 2.2 limit of 8 MiB. Fixed drives follow the configured floppy drives, so with A and B floppies the first hard disk is C. To boot CP/M-80 from a hard disk, copy `cpmboot.sys` to it as `cpm.sys` with `cpm80.sys` beside it; the selector reads them through the HDMAINT loader and CP/M-80 starts on that drive. The interchange test boots from floppy and uses the hard disk as a data volume.

## IBM PC and V20 adaptation

The included PC sources were adapted from `cpm86-kernel` at revision `c229fe92179cfc00bf30658d48b446da0f09eb0f`.

The 320 KiB medium has 40 cylinders, two heads, eight 512-byte sectors per track, 32 logical 128-byte records per track, 2,048-byte allocation blocks and 64 directory entries. Logical tracks 0–39 traverse head 0 forwards. Tracks 40–79 traverse head 1 from cylinder 39 down to 0. One reserved logical track provides 4,096 bytes. CCP and BDOS alone occupy 5,632 bytes in the historical layout. The donor puts its boot sector and loader in the reserved track and stores the system image in the filesystem. The V20 system uses that same loader and filesystem layout.

## Companion projects

| Project | Description |
|---------|-------------|
| [cpm86-kernel](https://github.com/tsupplis/cpm86-kernel)     | CP/M-86 1.1 distribution rebuilt from patched and reconstituted sources |
| [cpm80-kernel](https://github.com/tsupplis/cpm80-kernel)     | CP/M-80 2.2 distribution for v20 rebuilt from patched and reconstituted sources |
| [ccpm86-kernel](https://github.com/tsupplis/ccpm86-kernel)         | CCP/M-86 3.1 distribution rebuilt from patched and reconstituted sources |
| [cdos41-kernel](https://github.com/tsupplis/cdos41-kernel)         | Concurrent DOS 4.1 distribution rebuilt from patched and reconstituted sources |
| [cpm86-speedstart](https://github.com/tsupplis/cpm86-speedstart)     | CP/M-86 speedstart example and reconstituted sources |
| [cpm86-crossdev](https://github.com/tsupplis/cpm86-crossdev) | CP/M-86 cross development project (compilers, emulation and tools) |
| [cpm86-hacking](https://github.com/tsupplis/cpm86-hacking)   | CP/M-86 miscellaneous tools and PCE emulator helpers |
| [cpm86-cmdtools](https://github.com/tsupplis/cpm86-cmdtools) | CP/M-86 `.cmd` file manipulation tools |
| [cpm86-ports](https://github.com/tsupplis/cpm86-ports)       | CP/M-86 application ports in C and assembler |
| [cpm86-vi](https://github.com/tsupplis/cpm86-vi)             | STevie vi port for CP/M-86 and PC-DOS |
| [cpm86-msbasic](https://github.com/tsupplis/cpm86-msbasic)   | A recreation of MSBASIC-86 for CP/M-86 and PC-DOS 1.1 from gwbasic sources |
| [cpm86-menu](https://github.com/tsupplis/cpm86-menu)   | A submit replacement and a menu system for submit orchestration for CP/M-86 1.1 |
| [cpm86-make](https://github.com/tsupplis/cpm86-make)   | A simple submit based make tool for CP/M-86 |
| [pcdos11-hacking](https://github.com/tsupplis/pcdos11-hacking) | PC-DOS 1.1 distribution, tools and notes |
| [msdos40-kernel](https://github.com/tsupplis/msdos40-kernel) | MS-DOS 4.0 distribution, tools and notes |

## License

CP/M-derived material is covered by the [CP/M license](LICENSE.md); other material uses the [MIT license](LICENSE-bis.md), unless specified otherwise in a subdirectory.
