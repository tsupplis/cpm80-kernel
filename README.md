# CP/M-80 2.2 for the NEC V20

**This project is an add-on to CP/M-86 for IBM PCs with a NEC V20/V30.**
The OS floppies boot the standalone CP/M-80 kernel by default. The release
includes CP/M-80 and its optional 8086 boot selector. **You supply CP/M-86
from your own installation** for dedicated CP/M-86 or dual boot. Neither the floppy images nor `disks.zip` contains a CP/M-86 kernel.


The historical baseline is an 8080 CCP and BDOS for CP/M 2.2. Both assemble from the frozen sources and match the kernel carried by the archived `MOVCPM1.COM`. The standalone V20 system uses this CCP and the patched 8080 BDOS, with native IBM PC console and disk services.

<p align="center">
<img src="./images/cpm80.png" alt="CP/M-80 2.2 running on the NEC V20" width="48%">
<img src="./images/mbasic80.png" alt="Microsoft BASIC-80 running under CP/M-80" width="48%">
<br><sub>CP/M-80 2.2 on the NEC V20 &nbsp;·&nbsp; Microsoft BASIC-80</sub>
</p>

## Build

The layout follows `ccpm86-kernel`. The top-level Makefile delegates to `kernel/` and `commands/`. Each command has a self-contained Makefile with `all`, `check` and `clean`. Outputs are written beside the sources. Both the build and its checks run with the project’s entire `local/` directory absent.

```sh
make
make check
make -C commands/ed check
make clean
```

The build uses GNU Make, pcdev_hexcom, pcdev_hexpat, Perl (CCP HEX addresses only), TNYLPO (for MAC, RMAC and LINK), the CP/M-86 cross tools (`cpm86_asm86`, `cpm86_gencmd`, `pcdev_h862bin`) and shasum. PL/M commands use Thames with the ISIS tools and PL/M-80 3.1. The Makefiles invoke `isis` by name. If its default compiler differs, set `PLM80DIR` externally to the directory containing PL/M-80 3.1 and its overlays. Compiler scratch files use the command's own directory.

`make check` compares CCP and frozen BDOS to MOVCPM1.COM, both PC boot stages to their donor hashes, and maintained BDOS and commands to their expected historical or DRI-patched bytes. VER80 builds with `cpm_asm80` and `pcdev_hexcom`. Separate checks cover the MOVCPM relocator prefix and SYSGEN's emitted bytes. The sample CBIOS also assembles. [Source choices and patch review](patches.md)

## Boot

All three configurations use the same CP/M-86 boot sector and loader. The
loader opens `CPM.SYS` in user area 0. The contents of that file determine
what starts. Use a copy of the OS floppy when changing configurations.

| Configuration | Install as `CPM.SYS` | Other system files in user 0 |
| --- | --- | --- |
| Dedicated CP/M-86 | A byte-for-byte copy of **your own** CP/M-86 `CPM.SYS` | None required |
| Dedicated CP/M-80 (shipped default) | A byte-for-byte copy of this project's `kernel/cpm80.sys` | None required |
| CP/M-Boot selector | A byte-for-byte copy of this project's `kernel/cpmboot.sys` | Copy this project's kernel as `CPM80.SYS` and **your own unchanged CP/M-86 kernel** as `CPM86.SYS` |

With both kernels installed, the selector offers **1 for CP/M-80** and
**2 for CP/M-86**. With one installed it starts that kernel automatically.
With neither installed it reports the missing files. Each kernel starts in
native x86 mode. CP/M-80 then enters V20 8080 mode.

The loader enters the CMD code group at offset 2500h in x86 mode. The CP/M-80 startup in `kernel/cpm80.a86` owns the V20 transition and a 64 KiB 8080 address space. The 8080 BIOS in `kernel/v20bios.asm` calls native console and disk services. The kernel requires at least 80 KiB of conventional memory. The console reserves 24 rows for programs and the last row for the bright-yellow system name. It implements the CP/M-86 VT52 cursor, erase, scroll, attribute and function-key controls.

## Distribution and visual boot

`make dist` creates `disks.zip`. Each OS disk contains the standalone system as `CPM.SYS`, the optional selector as `CPMBOOT.SYS`, the command utilities, `DFORM.COM` and `VER80.COM`. The development disk contains the assemblers, linker, BASIC tools, runtime libraries, ED, PIP and SUBMIT.

| Capacity | OS disk (A) | Development disk (B) |
| --- | --- | --- |
| 320 KiB | `cpm80-320.img` | `cpm80-320-dev.img` |
| 720 KiB | `cpm80-720.img` | `cpm80-720-dev.img` |
| 1440 KiB | `cpm80-1440.img` | `cpm80-1440-dev.img` |

For a visual boot in PCE, run `./cpm80-pce 320` beside the images. Substitute `720` or `1440` for the other pairs. The launcher uses `cpm80.cfg`. Supply the PCE IBM PC/XT and VGA ROMs in `rom/` or set `PCE_ROM_DIR` to their directory. At the prompt, `VER80` shows the BDOS version, machine family, BDOS and BIOS addresses, and TPA size.

## Disk support

The OS and development floppies use CP/M-86 filesystem layouts. `DFORM B: [320]` formats a 320 KiB disk and verifies the result. It accepts drives A and B only. The new disk has the boot sector and loader. Copy the intended system file to it as `CPM.SYS` to make it bootable.

The BIOS also reads and writes existing Digital Research hard-disk partitions (MBR type DBh) with a CP/M-86 disk label, up to 8 MiB per supported volume. Fixed drives follow the configured floppy drives, so with A and B floppies the first hard disk is C. The interchange test boots from floppy and uses the hard disk as a data volume.

## Verification

Run the following after `make images`. The PCE tests use disposable media. The hard-disk check takes an existing CP/M-86 hard-disk image and tests a temporary copy.

```sh
python3 tests/cpmboot.py ../cpm86-kernel
python3 tests/cpmboot.py ../cpm86-kernel --media
python3 tests/cpmboot.py ../cpm86-kernel --dform
python3 tests/cpmboot.py ../cpm86-kernel --hard "$CPM86_HD_IMAGE"
```

## Source collection

| Location | Contents |
| --- | --- |
| `kernel/` | Working and frozen CCP, BDOS and skeletal CBIOS, MDS references, and the PC boot and BIOS donors |
| `commands/` | One directory per command, with the original module names in lowercase |
| `base/` | Eleven unmodified COM files from the historical collection, plus MOVCPM1 and SYSGEN1 as build references |
| `dev/` | Nine development binaries from the sibling CP/M-86 collection and RMAC from the Unix source archive |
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

### Binary comparison

In a temporary directory, the archived `MAC.COM` ran under ZXCC against the two unmodified source members using `zxcc mac.com os2ccp` and `zxcc mac.com os3bdos`. Both runs reported end of assembly. The comparison checked the Intel HEX checksums, placed each data record at its assembly address, filled reserved bytes and tail padding with zero, and compared the full module slots with the system image embedded in MOVCPM. Offsets below are from the start of the COM **file**.

| Module | Assembly origin | Reference in `MOVCPM1.COM` | Exact match | SHA-256 of compared bytes |
| --- | ---: | ---: | ---: | --- |
| CCP | 0000h | 0900h | 2,048 / 2,048 | `8eb7cc496850d69a33fcbd751d53965fb502eb57f5513690b0f7134253e07f4d` |
| BDOS | 0800h | 1100h | 3,584 / 3,584 | `449ddeeda1a9c1cc9cd0a093cdf470f2fed0e6651394e5b33674952838e5e442` |

`MOVCPM.COM` carries a second reference. Its six-byte serial fields contain `00 16 00 00 18 C1` at CCP offset 0328h and BDOS offset 0000h. The corresponding fields in `MOVCPM1.COM` and the frozen build are all zero. Those six differing bytes across the two modules account for the entire difference between the two 9,728-byte COM files.

The Unix source adapts both origins to relocatable sections and changes the BDOS BIOS-base expression for RMAC. For an independent local cross-check, the Unix SPR payloads also match the emitted bytes at these origins after applying their relocation bitmaps. These byte comparisons establish the pre-port baseline.

## Command sources and binary references

The historical source collection provides the following modules. The five PL/M commands also have address-to-source-line listings (`.LIN`). The binary comparison column compares the full files in `base/` and the supplied Unix binary archive, including padding. The project Makefiles check the rebuilt bytes. PCE media tests exercise VER80 and PIP on the V20.

| Command | Historical sources | Historical COM versus Unix rebuild |
| --- | --- | --- |
| ASM | `AS0COM`, `AS1IO`, `AS2SCAN`, `AS3SYM`, `AS4SEAR`, `AS5OPER`, `AS6MAIN` (.ASM) | Same first 8,171 bytes, then 21 zero bytes. The Unix source changes the 1.4 banner to 2.0 and adds the scanner change found in the binary. |
| DDT | `DDT0MOV.ASM` relocator, `DDT1ASM.ASM` assembler/disassembler, `DDT2MON.ASM` monitor | 307 differing bytes at equal length. The Unix build relocates and links the two body modules before overlaying the relocator. |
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

### Build references

The Unix archive's `Makefile` and `making.txt` give an existing rebuild path for nine commands. The five PL/M commands use PL/M-80, the ISIS linker/locator, PLM80.LIB and a small assembly BDOS binding (`mcd80.asm` or `mcd80p.asm`). The build notes specify compiler 3.1 for historical binary comparisons and use Thames and ZXCC. The build invokes the locally installed tools through the paths described above.

A second route uses Mark Ogden's C ports of PL/M-80 4.0 and the Intel assembler, the reconstructed `systemlib.asm`, and two link addresses to derive DDT's relocation bitmap. That command toolchain can be evaluated independently of the verified MAC kernel build. The upstream BDOS enables deblocking patch 1 by default, so its build settings matter for comparisons. [ivop/cpm22-from-source](https://github.com/ivop/cpm22-from-source)

A separate verification source reformats CCP and BDOS for Macro Assembler AS. Its maintainer reports agreement with several distribution disks apart from serialization. [brouhaha/cpm22](https://github.com/brouhaha/cpm22)

## IBM PC and V20 adaptation

The donor below is the sibling `cpm86-kernel` checkout at revision `c229fe92179cfc00bf30658d48b446da0f09eb0f`.

| Port file or responsibility | Donor or constraint |
| --- | --- |
| `kernel/boot.a86` | The donor's 320 KiB image target uses `commands/dskmaint/bootsect.a86`. |
| `kernel/loader.a86` | `commands/dskmaint/loader.a86` searches the directory for CPM.SYS or CCPM.SYS and enters a CP/M-86 system image. Both standalone kernels use the same entry contract. |
| `kernel/pcbioexp.a86` | Byte-identical CP/M-86 EXP BIOS reference for the PC console, disks and the V20 bridge. The native CP/M-80 BIOS ports the required routines into separately assembled modules. |
| `kernel/cpm80.a86` and `kernel/v20bios.asm` | `pc816.lib` shows BRKEM entry, CALLN register transfer and RETEM. Its existing bridge also forwards BDOS to x86. With BDOS running in 8080 mode, the BIOS services are the intended native boundary. |
| Disk tables and image ordering | `diskdefs` (`cpm86-320`), `tools/mk320.py` and `tools/cpm86twist.py` describe and implement the existing image layout. |

The 320 KiB medium has 40 cylinders, two heads, eight 512-byte sectors per track, 32 logical 128-byte records per track, 2,048-byte allocation blocks and 64 directory entries. Logical tracks 0–39 traverse head 0 forwards. Tracks 40–79 traverse head 1 from cylinder 39 down to 0. One reserved logical track provides 4,096 bytes. CCP and BDOS alone occupy 5,632 bytes in the historical layout. The donor puts its boot sector and loader in the reserved track and stores the system image in the filesystem. The V20 system uses that same loader and filesystem layout.

The sibling's `cpm80/asm.com` matches the historical ASM exactly. Its DDT differs in six bytes and its LOAD adds 63 bytes of 1Ah. For consistent provenance, all `base/` binaries come from `cpm2-plm.zip`. The nine sibling binaries and the Unix-source RMAC are in `dev/`. Its LINK matches archived LINK, while its MAC differs in ten bytes. The original inventory comparison used archived MAC. The maintained Makefile uses the sibling MAC and checks the frozen and DRI-patched BDOS separately.
