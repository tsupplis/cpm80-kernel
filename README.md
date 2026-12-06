# CP/M-80 2.2 for the NEC V20

**This project is an add-on to CP/M-86 for IBM PCs with a NEC V20/V30.**
The OS floppies boot the standalone CP/M-80 kernel by default. The release
includes CP/M-80 and its optional 8086 boot selector. **You supply CP/M-86
from your own installation** for dedicated CP/M-86 or dual boot. Neither the floppy images nor `disks.zip` contains a CP/M-86 kernel.


The historical baseline is an 8080 CCP and BDOS for CP/M 2.2. The standalone V20 system uses this CCP and the patched 8080 BDOS, with native IBM PC console and disk services.

<p align="center">
<img src="./images/cpm80.png" alt="CP/M-80 2.2 running on the NEC V20" width="48%">
<img src="./images/mbasic80.png" alt="Microsoft BASIC-80 running under CP/M-80" width="48%">
<br><sub>CP/M-80 2.2 on the NEC V20 &nbsp;·&nbsp; Microsoft BASIC-80</sub>
</p>

## Build

| Project | Description |
| --- | --- |
| [cpm86-crossdev](https://github.com/tsupplis/cpm86-crossdev) | Cross-development toolkit for building the kernel, commands and distribution |
| [Intel tools](https://github.com/ogdenpm/intel80tools) | PL/M-80 3.1 compiler and ISIS tools for rebuilding the PL/M commands |
| [pce-286](https://github.com/tsupplis/pce-286) | NEC V20 emulator for interactive boot and regression tests |

The project builds from this checkout alone using the tools listed above. The top-level Makefile delegates to `kernel/` and `commands/`. Each command has a self-contained Makefile with `all`, `check` and `clean`. Outputs are written beside the sources. Both the build and its checks run with the project’s entire `local/` directory absent.

```sh
make
make check
make -C commands/ed check
make clean
```

The Makefiles use GNU Make, Perl and shasum. CP/M assemblers and the linker run under TNYLPO. PL/M commands run under Thames via `isis`. If its default compiler differs, set `PLM80DIR` to the directory containing PL/M-80 3.1 and its overlays.

[Source choices and patch review](patches.md)

## Boot

All three configurations use the same CP/M-86 boot sector and loader. The
loader searches for `CPM.SYS` across user areas 0–15. Install a single
copy in user 0 to keep the boot choice unambiguous. The selector searches
user 0 for its two kernels. Use a copy of the OS floppy when changing configurations.

| Configuration | Install as `CPM.SYS` | Other system files in user 0 |
| --- | --- | --- |
| Dedicated CP/M-86 | A byte-for-byte copy of **your own** CP/M-86 `CPM.SYS` | None required |
| Dedicated CP/M-80 (shipped default) | A byte-for-byte copy of this project's `kernel/cpm80.sys` | None required |
| CP/M-Boot selector | A byte-for-byte copy of this project's `CPMBOOT.SYS` | Copy this project's kernel as `CPM80.SYS` and **your own unchanged CP/M-86 kernel** as `CPM86.SYS` |

With both kernels installed, the selector offers **1 for CP/M-80** and
**2 for CP/M-86**. With one installed it starts that kernel automatically.
With neither installed it reports the missing files. Each kernel starts in
native x86 mode. CP/M-80 then enters V20 8080 mode.

The loader enters the CMD code group at offset 2500h in x86 mode. The CP/M-80 startup in `kernel/cpm80.a86` owns the V20 transition and a 64 KiB 8080 address space. The 8080 BIOS in `kernel/v20bios.asm` calls native console and disk services. The kernel requires at least 80 KiB of conventional memory. The console reserves 24 rows for programs and the last row for the bright-yellow status text (`CP/M-80 V2.2 U0` at startup). The number after U identifies the active CP/M user area. It implements the CP/M-86 VT52 cursor, erase, scroll, attribute and function-key controls.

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

Recall keeps the last nonempty line, up to 127 characters, and respects
each application's input buffer size. A blank line or Ctrl-U preserves
the previous entry. Raw keyboard input keeps its VT52 and function-key
mappings. With wrapping disabled or a video escape sequence pending,
function 10 uses the original CP/M 2.2 input routine.

## Distribution and visual boot

`make dist` creates `disks.zip`. Each OS disk contains the standalone system as `CPM.SYS`, the optional selector as `CPMBOOT.SYS`, the command utilities including DDT80, `DFORM.COM`, `VER80.COM`, and the CP/M 2.2 help reader. Run `HELP80` for the topic index or `HELP80 USER` for a command. Keep `HELP80.HLP` on the current drive. The development disk also carries `CPMBOOT.SYS` as a spare selector. Its tools include ASM80, MAC80, RMAC80, LINK80, LIB80, the SID80 debugger (SID 1.4), the BASIC tools and runtime libraries, ED, PIP and SUBMIT. Both disks include ASM80 and Digital Research’s HEXCOM 3.0, built from `HEXCOM.ASM` in `cpm3-s.zip`. At the CP/M prompt, `HEXCOM NAME` converts `NAME.HEX` to `NAME.COM`.

| Capacity | OS disk (A) | Development disk (B) |
| --- | --- | --- |
| 320 KiB | `cpm80-320.img` | `cpm80-320-dev.img` |
| 720 KiB | `cpm80-720.img` | `cpm80-720-dev.img` |
| 1440 KiB | `cpm80-1440.img` | `cpm80-1440-dev.img` |

For a visual boot in PCE, run `./cpm80 320` beside the images. Substitute `720` or `1440` for the other pairs. The launcher uses `cpm80.cfg`. Supply the PCE IBM PC/XT and VGA ROMs in `rom/` or set `PCE_ROM_DIR` to their directory. At the prompt, `VER80` shows the BDOS version, machine family, BDOS and BIOS addresses, and TPA size.

## Disk support

The floppy BIOS reads one side of a track at a time when there is room between the kernel and the 8080 memory bank. At the 80 KiB minimum it caches one 512-byte sector. If a track read fails, it retries the sector the program requested. Writes reach the disk before the BIOS returns.

The OS and development floppies use CP/M-86 filesystem layouts. `DFORM B: [320]` formats a 320 KiB disk and verifies the result. It accepts drives A and B only. The new disk has the boot sector and loader. Copy the intended system file to it as `CPM.SYS` to make it bootable.

The BIOS also reads and writes existing Digital Research hard-disk partitions (MBR type DBh) with a CP/M-86 disk label, up to 8 MiB per supported volume. Fixed drives follow the configured floppy drives, so with A and B floppies the first hard disk is C. The interchange test boots from floppy and uses the hard disk as a data volume.

## Verification

Run these checks after `make images`. They use the included media tools,
disk definitions and PCE config, and the same ROMs as the visual launcher.
All guest writes go to disposable copies.

```sh
python3 tests/cpmboot.py
python3 tests/cpmboot.py --media
python3 tests/cpmboot.py --dform
```

For interoperability tests, supply your own CP/M-86 system file. The
hard-disk test also uses your CP/M-86 PIP.CMD and an existing DR hard-disk image.

```sh
python3 tests/cpmboot.py --cpm86 "$CPM86_SYS"
python3 tests/cpmboot.py --hard "$CPM86_HD_IMAGE" --cpm86 "$CPM86_SYS" --pip86 "$CPM86_PIP"
```

## Source collection

| Location | Contents |
| --- | --- |
| `kernel/` | Working and frozen CCP, BDOS and skeletal CBIOS, MDS references, and the PC boot and BIOS donors |
| `commands/` | One directory per command, with the original module names in lowercase |
| `base/` | Eleven unmodified COM files from the historical collection, plus MOVCPM1 and SYSGEN1 as build references |
| `dev/` | Nine development binaries from the CP/M-86 collection, RMAC from the Unix source archive and the original LIB 1.1 and SID 1.4 binaries from DRI disk 09 (`lastdri/09/LIB.CPM` and `SID.CPM`) |
| `local/` | The four input archives and their file inventory |

`local/FILES.txt` records every ZIP member, its size and SHA-256, and the destination of each extracted file. It also identifies the donor revision for the development binaries. Archive member bytes, including line endings and CP/M end-of-file bytes, are preserved. The two license files supplied with the project are at the root.

| Archive | Members | Role |
| --- | ---: | --- |
| `cpm2-plm.zip` | 56 | Historical source and binary collection, including alternate BDOS, ED, SYSGEN and MOVCPM files |
| `cpm22src_unix.zip` | 57 | Unix rebuild sources, Makefile, BDOS bindings, host-side conversion tools and later HELP material |
| `cpm22bin_unix.zip` | 16 | Unix rebuild outputs, including separate CCP and BDOS in SPR and PRL formats |
| `cpm22pat.zip` | 41 | Patch and application notes and supporting files. Patch 01 describes a lost last block with the optional deblocking algorithm. Assess it when choosing the BIOS write policy. |

## Kernel baseline

| Frozen file | Member of `cpm2-plm.zip` | Identification |
| --- | --- | --- |
| `ccporg.asm` | `OS2CCP.ASM` | CP/M 2.2 CCP. The archived source already documents a correction to the DI/HLT instruction word. |
| `bdosorg.asm` | `OS3BDOS.ASM` | CP/M 2.2 BDOS. The alternate `OS3BDOS1.ASM` is identified as the Caldera copy by the archive README. Its console input path loses the jump to `backx` and the `notx` label. |
| `cbiosorg.asm` | `CBIOS.ASM` | Skeletal 8080 BIOS with the standard jump vector and a 20 KiB example memory map |
| `os4bios.asm` | `OS4BIOS.ASM` | MDS-800 single-density BIOS. The archive's `BIOS.ASM` is byte-identical. |
| `os1boot.asm` | `OS1BOOT.ASM` | Historical 8080 MDS-800 cold-start loader |
| `deblock.asm` | `DEBLOCK.ASM` | Historical blocking/deblocking example |
| `diskdef.lib` | `DISKDEF.LIB` | Historical disk-definition macros |

## Command sources and binary references

The historical source collection provides the following modules. The five PL/M commands also have address-to-source-line listings (`.LIN`). The binary comparison column compares the full files in `base/` and the supplied Unix binary archive, including padding. The project Makefiles check the rebuilt bytes. PCE media tests exercise VER80 and PIP on the V20.

| Command | Historical sources | Historical COM versus Unix rebuild |
| --- | --- | --- |
| ASM | `AS0COM`, `AS1IO`, `AS2SCAN`, `AS3SYM`, `AS4SEAR`, `AS5OPER`, `AS6MAIN` (.ASM) | Same first 8,171 bytes, then 21 zero bytes. The Unix source changes the 1.4 banner to 2.0 and adds the scanner change found in the binary. |
| DDT80 | `DDT0MOV.ASM` relocator, `DDT1ASM.ASM` assembler/disassembler, `DDT2MON.ASM` monitor | 307 differing bytes at equal length. The Unix build relocates and links the two body modules before overlaying the relocator. |
| DUMP | `DUMP.ASM` | Same first 275 bytes, then 237 additional bytes in the archived COM |
| ED | `ED.PLM`, `ED20PAT.ASM` assembly speedup | Archived `ED.COM` differs. Alternate `ED1.COM` matches all 6,564 Unix bytes, followed by 92 bytes of 1Ah. |
| LOAD | `LOAD.PLM` | Exact, 1,729 bytes |
| PIP | `PIP.PLM`, `OS5TRINT.SRC` transient BDOS interface | Same first 7,346 bytes, then 78 zero bytes |
| STAT | `STAT.PLM` | Exact, 5,121 bytes |
| SUBMIT | `SUBMIT.PLM` | Exact, 1,226 bytes |
| XSUB | `XSUB0.ASM` relocator, `XSUB1.ASM` resident buffered-input handler | 190 differing bytes at equal length. The Unix source uses a relocatable section and changes how the end-of-module stack space is represented. |
| MOVCPM | `CPMOVE.ASM` relocator plus a separately supplied system image and relocation information | Unix archive omits this machine-specific build |
| SYSGEN | `SYSGEN.ASM` system-track installer | Unix archive omits this machine-specific build |

The Unix binary README attributes DDT and XSUB differences to the contents of unused areas. The counts above are direct comparisons. Classifying each differing byte would require the corresponding assembly and link maps. MOVCPM and SYSGEN are historical installation references. The PC uses the CP/M-86 boot track and a filesystem-resident system image.

## IBM PC and V20 adaptation

The included PC sources were adapted from `cpm86-kernel` at revision `c229fe92179cfc00bf30658d48b446da0f09eb0f`.

| Port file or responsibility | Donor or constraint |
| --- | --- |
| `kernel/boot.a86` | The donor's 320 KiB image target uses `commands/dskmaint/bootsect.a86`. |
| `kernel/loader.a86` | `commands/dskmaint/loader.a86` searches the directory for CPM.SYS or CCPM.SYS and enters a CP/M-86 system image. Both standalone kernels use the same entry contract. |
| `kernel/pcbioexp.a86` | Byte-identical CP/M-86 EXP BIOS reference for the PC console, disks and the V20 bridge. The native CP/M-80 BIOS ports the required routines into separately assembled modules. |
| `kernel/cpm80.a86` and `kernel/v20bios.asm` | `pc816.lib` shows BRKEM entry, CALLN register transfer and RETEM. Its existing bridge also forwards BDOS to x86. With BDOS running in 8080 mode, the BIOS services are the intended native boundary. |
| Disk tables and image ordering | `diskdefs` (`cpm86-320`), `tools/mk320.py` and `tools/cpm86twist.py` describe and implement the existing image layout. |

The 320 KiB medium has 40 cylinders, two heads, eight 512-byte sectors per track, 32 logical 128-byte records per track, 2,048-byte allocation blocks and 64 directory entries. Logical tracks 0–39 traverse head 0 forwards. Tracks 40–79 traverse head 1 from cylinder 39 down to 0. One reserved logical track provides 4,096 bytes. CCP and BDOS alone occupy 5,632 bytes in the historical layout. The donor puts its boot sector and loader in the reserved track and stores the system image in the filesystem. The V20 system uses that same loader and filesystem layout.

The CP/M-86 collection’s `ASM80.COM` matches the historical ASM exactly. Its DDT differs in six bytes and its LOAD adds 63 bytes of 1Ah. For consistent provenance, all `base/` binaries come from `cpm2-plm.zip`. The reference copies of ASM and DDT are stored as `base/asm80.com` and `base/ddt80.com`. The nine imported binaries and the Unix-source RMAC are in `dev/`. Its LINK matches archived LINK, while its MAC differs in ten bytes. The original inventory comparison used archived MAC. The maintained Makefile uses the included MAC80 and checks the frozen and DRI-patched BDOS separately.

---

## Companion projects

| Project | Description |
|---------|-------------|
| [cpm86-kernel](https://github.com/tsupplis/cpm86-kernel)     | CP/M-86 1.1 distribution rebuilt from patched and reconstituted sources |
| [cpm80-kernel](https://github.com/tsupplis/cpm80-kernel)     | CP/M-80 2.2 distribution for v20 rebuilt from patched and reconstituted sources |
| [ccpm86-kernel](https://github.com/tsupplis/ccpm86-kernel)         | CCP/M-86 3.1 distribution rebuilt from patched and reconstituted sources |
| [cdos41-kernel](https://github.com/tsupplis/cdos41-kernel)         | Concurrent DOS 4.1 distribution rebuilt from patched and reconstituted sources |
| [cpm86-speedstart](https://github.com/tsupplis/cpm86-speedstart)     | CP/M-86 speedstart example and reconstituted sources |
| [cpm86-crossdev](https://github.com/tsupplis/cpm86-crossdev) | Unix CP/M-86 cross development project (compilers, emulation and tools) |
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
