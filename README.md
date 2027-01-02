# CP/M-80 2.2 for IBM PCs and compatibles with a NEC V20/V30

Releases include ready-to-boot disk images. The distribution builds from source. Deep code reviews and bug fixing has been performed.

## Synopsis

- CP/M-80 boots standalone by default. The optional 8086 selector adds dual boot to an existing [CP/M-816](https://github.com/tsupplis/cpm86-kernel) floppy or hard disk.
- Both systems run CP/M 2.2 applications. Booting CP/M-80 separately also allows integration and regression testing.
- The V20/V30 runs 8080 code directly with 81 KiB of RAM. The resident Z80 interpreter requires 85 KiB.
- Both modes share the CP/M 2.2 BDOS, console, disks and 58.25 KiB TPA.
- For Turbo Pascal, type `RUNZ80 TURBO`. The launcher is `RUNZ80.COM` on CP/M-80 and `RUNZ80.CMD` on CP/M-816. Use `.ZPM` to distinguish Z80 programs from 8080 programs with the same name.
- The CCP supports command-line editing, recall and command lookup in user 0.
- The EDIX full-screen editor is also [distributed independently for other CP/M-80 systems](#edix-for-other-cpm-80-systems) in `edix.zip`.
- CP/M-80 can read and write CP/M-86 disks and format floppies. HDMAINT prepares bootable hard disks directly from CP/M-80.
- Releases include ready-to-boot images in `disks.zip` and fixes from a detailed code review.

[Build from source and run regression tests](BUILD.md) · [CP/M 2.2 patch notes](patches.md)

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

## Distribution and visual boot

| Capacity | OS disk (A) | Development disk (B) |
| --- | --- | --- |
| 320 KiB | `cpm80-320.img` | `cpm80-320-dev.img` |
| 720 KiB | `cpm80-720.img` | `cpm80-720-dev.img` |
| 1440 KiB | `cpm80-1440.img` | `cpm80-1440-dev.img` |

- Put the PCE IBM PC/XT and VGA ROMs in `media/rom/` or set `PCE_ROM_DIR`.
- Run `./media/cpm80 320` from the repository root. Use `720` or `1440` for the other images. The launcher reads `media/cpm80.cfg`.
- At the prompt, try `VER80`, `HELP80` or `HELP80 USER`.

### EDIX for other CP/M-80 systems

Use `edix.zip` to install EDIX on an existing CP/M-80 system without installing
the IBM PC disk images. The kit includes `EDIX.COM`, the `EDCONF.COM`
configurator and eight terminal profiles for an 80-column, 24-row display.
The default is the IBM PC VT52 console.

Copy both programs and the matching `.CFG` file to a writable CP/M disk.
For a VT100, run `EDCONF EDIX.COM VT100.CFG` at the CP/M prompt.
This stores the screen codes and key bindings in `EDIX.COM`. Once configured,
only `EDIX.COM` is needed to run the editor.

See `README.TXT` in the kit or the [EDIX guide](commands/edix/README.md)
for the supported terminals and instructions for customizing a profile.

## Boot

Work on a copy of the OS disk. The loader searches users 0–15, so keep a single `cpm.sys` in user 0.

| Boot mode | Copy as `cpm.sys` | Additional files in user 0 |
| --- | --- | --- |
| CP/M-80 (default) | `kernel/cpm80.sys` | — |
| CP/M-86 | Your CP/M-86 `cpm.sys` | — |
| Dual boot | `cpmboot.sys` | `cpm80.sys` and your CP/M-86 kernel as `cpm86.sys` or CCP/M-86 kernel as `ccpm86.sys` |

- Press `1` for CP/M-80 or `2` for CP/M-86. CP/M-86 starts after three seconds by default.
- `ccpm86.sys` takes precedence over `cpm86.sys`. A single kernel boots automatically. If neither is present, press any key to reboot.
- On cold boot, the CCP runs `SUBMIT PROFILE.SUB` if the profile exists on the boot drive in the active user area. A pending `$$$.sub` takes priority. Warm boots skip the profile.

### Warm restart between CP/M-80 and CP/M-86

On a V20/V30, put these files in user 0 of the disk the BIOS boots.

| Installed file | Source |
| --- | --- |
| CPM.SYS | `kernel/cpmboot.sys` (updated selector) |
| CPM80.SYS | `kernel/cpm80.sys` (updated for GO86) |
| CPM86.SYS | Your single-user PC CP/M-86 or CP/M-816 system |
| GO80.CMD | `commands/go80/go80.cmd` |
| GO86.COM | `commands/go86/go86.com` |

Save and close files, stop resident programs and copy anything needed
from M: before restarting. Make the boot drive current and leave the
disk in place. Remove bootable floppies when switching on a hard disk.

- Run `GO80` from single-user CP/M-86 or CP/M-816 to load CP/M-80.
  If M: is configured, GO80 asks before discarding its contents.
  Use `GO80 [Q` or `GO80 [Q]` to skip that confirmation only.
  CCP/M-86 is unsupported. Normal CP/M-80 cold-start rules for
  `$$$.SUB` and `PROFILE.SUB` apply.
- Run `GO86` directly from the updated CP/M-80 prompt to load
  `CPM86.SYS` even when `CCPM86.SYS` is present. The command refuses
  to run under RUNZ80 or CP/M-816's 8080 emulation.

Each command checks the selector and target system in user 0 on the
current drive, then requests a BIOS warm restart. The selector skips the
menu once. Neither command changes the BIOS boot order or active partition.
If the BIOS clears the request or boots another drive, the selector
follows its usual startup policy.

## Z80 programs

```text
RUNZ80 [d:]program[.ZPM|.COM] [arguments]
```

- `RUNZ80 TURBO` tries `TURBO.ZPM` then `TURBO.COM`. `RUNZ80 B:TURBO.COM` selects that file explicitly.
- Compare `VER80` and `RUNZ80 VER80` to check the CPU mode.
- RUNZ80 loads 1–448 records (56 KiB maximum, 0100h–E0FFh). Empty or oversized files give `RUNZ80: bad load.`
- Programs share the 8080 BDOS and BIOS and can reuse the CCP space. Warm boot restores the CCP in 8080 mode.
- Port reads return FFh. Writes are ignored and interrupts are not emulated.

## Command-line editing

The CCP and programs using BDOS function 10 share the CP/M-86 EXP editing keys.

| Action | Keys |
| --- | --- |
| Move left or right | Left (Ctrl-A) or Right (Ctrl-F) |
| Beginning or end of line | Home or End. Ctrl-B switches between them. |
| Delete previous character | Backspace or Rubout |
| Delete at cursor | Delete or Ctrl-G |
| Delete to beginning or end | Ctrl-X or Ctrl-K |
| Recall last nonempty line | Up or Ctrl-W on an empty line, otherwise move to end |
| Clear line | Ctrl-U |
| Retype line | Ctrl-R |
| Continue on next row | Ctrl-E |
| Toggle printer echo | Ctrl-P |
| Cancel command and warm boot | Ctrl-C at the CCP prompt |

- The CCP accepts 127 characters. Editing and Return still work at the limit.
- Recall respects the application's buffer size. Ctrl-U and empty lines preserve the previous entry.
- Only the text from the first changed character is redrawn. The cursor is off while text is repainted or the cursor moves several cells.
- Raw input retains VT52 and function-key mappings. With wrapping off or an escape sequence pending, BDOS uses the original CP/M 2.2 line editor.

## Printing and serial transfers

The supplied PCE configuration connects the CP/M list device to LPT1
and the punch and reader to COM1. These BIOS devices work in both 8080
mode and RUNZ80. The assignments are fixed.

| Command or key | Result |
| --- | --- |
| `PIP LST:=NOTES.TXT` | Append text up to Ctrl-Z to `printer.txt` in the launch directory (`media/` with the supplied launcher). |
| Ctrl-P | Toggle printer echo during line input. |
| `PIP PUN:=NOTES.TXT` | Send text over COM1 with the CP/M punch leader, Ctrl-Z and trailer. |
| `PIP NOTES.TXT=RDR:` | Receive text over COM1. Wait for the reader prompt, then send the text followed by Ctrl-Z. Ctrl-C at the guest keyboard cancels the wait and preserves the original file. Other keys typed while waiting are discarded. |

PIP reuses `NAME.$$$` for each copy to `NAME.EXT`, or `NAME.$P$` for a
literal `NAME.$$$` destination. An interrupted copy can leave this work file
behind. Retrying replaces it automatically. Keep other files under different
names. PIP refuses a copy if the work file is itself an input.

A failed PIP command or a failed direct printer or punch write stops the
active SUBMIT batch. The CCP cancels the queue on its original drive
under its original user, even if the command copied files across drives.

PCE prints the COM1 pseudo-terminal path after `char-pty:` at startup.
Open that path from a second terminal in raw mode before transferring.
COM1 uses 9600 baud, 8 data bits, no parity and one stop bit. PIP's
reader takes seven-bit text. Applications using BDOS directly can
transfer all eight bits. The punch leader and trailer each contain
40 NUL bytes.

## Tools

The CCP handles `DIR`, `ERA`, `REN`, `SAVE`, `TYPE` and `USER` and searches user 0 for commands.
The `80` suffix distinguishes CP/M-80 tools from their CP/M-86 counterparts.

| OS disk (A) | Function |
| --- | --- |
| `ASM80` | 8080 assembler with the DRI phase-error fix |
| `CLS` | Clear screen and home cursor |
| `DDT80` | Debugger and relocator |
| `DFORM` | Floppy formatter from [CP/M-86 dform](https://github.com/tsupplis/cpm86-kernel/tree/main/commands/dform) |
| `DUMP` | Hex dump |
| `ED` | Line editor |
| [`EDIX filename`](commands/edix/edix.plm) | Full-screen editor. Ctrl-S saves, Ctrl-Q quits. |
| `GO80` | Warm restart from single-user CP/M-86 into CP/M-80. `[Q]` skips the M: warning. |
| `GO86` | Warm restart from CP/M-80 into single-user CP/M-86. |
| [`HDMAINT`](commands/hdmaint/README.md) | Manage CP/M hard disk partitions, refresh boot code and relocate bad zones |
| `HELP80 [topic]` | Command help. Keep `help80.hlp` on the current drive. |
| `HEXCOM NAME`, `LOAD NAME` | Convert `NAME.HEX` to `NAME.COM` |
| [`MORE filename`](commands/more/more.plm) | Page through text. Q or Ctrl-C quits. |
| `PIP` | File transfer with DRI fixes |
| [`RUNZ80`](commands/runz80/runz80.asm) | Z80 interpreter |
| `STAT` | Disk and file status |
| `SUBMIT` | Batch commands |
| `VER80` | BDOS version, CPU mode, BDOS and BIOS addresses, TPA size |
| `XSUB` | Supply input to programs from a batch file |

- EDIX wraps at column 80. Up/Down move by screen row, Home/End by file line. Ctrl-B marks text for Ctrl-C (copy), Ctrl-X (cut) or Ctrl-V (paste).
- SUBMIT keeps its queue on the original drive and user across warm boots. `USER` changes the user for subsequent commands.
- Disk B includes ASM80, MAC80, RMAC80, LINK80, LIB80, SID80 (SID 1.4), HEXCOM 3.0, BASIC tools and libraries, the `BCLOAD` header for BRUN, ED, PIP, SUBMIT and a spare `cpmboot.sys`.
- `ASM80` removes the old `.HEX` and `HEXCOM` removes the old `.COM` once setup succeeds. A failed build leaves no output under that name. Missing input, a read-only target or an occupied work file leaves the previous output intact.
- MAC80 2.1 is a local revision of MAC 2.0 that closes the listing and symbol files only once.
- Command sources are in `commands/`. The original binaries in `base/` are for build checks. MOVCPM and SYSGEN are build references only.

## Disk support

| Media | Drives | Preparation |
| --- | --- | --- |
| 320 KiB floppy | A, B | `DFORM B:` |
| 720 KiB floppy | A, B | `DFORM B: [720]` |
| 1440 KiB floppy | A, B | `DFORM B: [1440]` |
| Hard disk | Up to two, following the floppies | `HDMAINT` (DR partition DBh, CP/M-86 label) |

- DFORM formats, verifies and installs the loader. Add `cpm.sys` to boot. For a standalone hard disk, boot the OS floppy and run [HDMAINT](commands/hdmaint/README.md). With two floppies, install the kernel on the first hard disk in user 0 with `PIP C:CPM.SYS=A:CPM.SYS`.
- CP/M-80 reads and writes CP/M-86 volumes up to 31.5 MiB (8 KiB blocks). Maximum file size is 8 MiB.

## IBM PC and V20 adaptation

- The PC loader starts `kernel/cpm80.a86` in x86 mode at offset 2500h. It switches the V20/V30 to 8080 mode.
- The 8080 BIOS (`kernel/v20bios.asm`) calls native PC disk, console, printer and serial services. The Z80 interpreter runs outside the 64 KiB 8080 address space.
- The VT52 console reserves 24 lines for applications. Line 25 shows the active user (`CP/M-80 V2.2 U0` at startup).
- PC sources adapted from `cpm86-kernel` revision `c229fe92179cfc00bf30658d48b446da0f09eb0f`.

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
