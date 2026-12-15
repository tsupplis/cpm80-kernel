# Building and testing

## Build

| Project | Description |
| --- | --- |
| [cpm86-crossdev](https://github.com/tsupplis/cpm86-crossdev) | Cross-development toolkit for building the kernel, commands and distribution |
| [Intel tools](https://github.com/ogdenpm/intel80tools) | PL/M-80 3.1 compiler and ISIS tools for rebuilding the PL/M commands |
| [pce-286](https://github.com/tsupplis/pce-286) | NEC V20 emulator for interactive boot and regression tests |

The project builds from this checkout alone using the tools listed above. The top-level makefile delegates to `kernel/`, `commands/` and `media/`. Each command has a self-contained makefile with `all`, `check` and `clean`. Outputs are written beside the sources.

```sh
make
make check
make -C commands/ed check
make clean
```

The makefiles use GNU Make, Perl and shasum. CP/M assemblers and the linker run under TNYLPO. PL/M commands run under Thames via `isis`. If its default compiler differs, set `PLM80DIR` to the directory containing PL/M-80 3.1 and its overlays.

`make images` copies the six release floppies from `media/` to the root. `make dist` also creates `disks.zip`.

DFORM embeds its own 4096-byte `commands/dform/boottrk.dat`. The top-level build
checks it against the first track of the 320 KiB image. After a boot-stage
change, verify the rebuilt stages, update `kernel/boot.sha`, then refresh
the track from the newly built image when the comparison reports a mismatch.

```sh
dd if=media/cpm80-320.img of=commands/dform/boottrk.dat bs=4096 count=1
make -C commands/dform clean
make check
```

## Verification

Run the module checks from the repository root in a terminal. Each isolated
kernel build gets one source file, its declared interfaces and the kernel Makefile.
DFORM gets its own sources and boot track in a checkout without a kernel directory.
The 8080 builds also get the project's MAC assembler. The tests compare the
resulting files byte for byte with the integrated build.

```sh
make
make -C kernel check cpmboot.sys
python3 tests/modules.py
```

The Makefile selects the historical or PC build explicitly. The PC build uses
`map80.lib` for guest addresses and `pcio.lib` for native entry points. The
CBIOS passes both disk table addresses on selection. Its public service stub
is shared by V20 and Z80 execution. The build rejects movement of either
service entry or growth of BDOS into the CCP state bytes.

Run these checks after `make images`. They use the included media tools,
disk definitions and PCE config, and the same ROMs as the visual launcher.
All guest writes go to disposable copies.

```sh
python3 tests/cpmboot.py
python3 tests/cpmboot.py --media
python3 tests/cpmboot.py --dform
python3 commands/runz80/test/runz80.py
```

The boot tests use `media/ref/cpm.sys` and `media/ref/ccpm.sys`. CCP/M-86
tests use 640 KiB of RAM. Use `--cpm86` to try another CP/M-86 image.
The optional hard-disk test also takes a CP/M-86 pip.cmd and a DR hard-disk image.
The image must be bootable (created by HDMAINT). When its volume is larger than
8 MiB, the test also boots CP/M-80 from it and copies a file above 8 MiB.

```sh
python3 tests/cpmboot.py --cpm86 "$CPM86_SYS"
python3 tests/cpmboot.py --hard "$CPM86_HD_IMAGE" --cpm86 "$CPM86_SYS" --pip86 "$CPM86_PIP"
```

## Tracking CP/M-86 EXP changes

Last reviewed against `cpm86-kernel` commit `51ff994`. The original December 5
port predates the move of `pcbioexp.a86` into `kernel/`. For the next review,
run `git log --follow -p 51ff994..HEAD -- kernel/pcbioexp.a86` in the EXP
checkout and repeat for the relevant files below. Check local changes with
`git diff HEAD` there. Both builds remain independent.

| EXP source in `kernel/` | CP/M-80 counterpart in `kernel/` |
| --- | --- |
| `pcbioexp.a86` keyboard and video from `KEYSTAT` through `VIDCOM1`, tables from `PFKSCAN` through `ESCJMP` | `pcvideo.a86` keeps the VT52 handlers and tables. Mode setup, status row and device routing are local. |
| `lineedit.lib` from `le_edit` through `rl_copy` | `lineedit.a86` uses the same editing algorithm. Check `ed_put`, `ed_stored` and `ed_prev` together. Keyboard translation lives in `pcvideo.a86`. LIST shares the screen, so the editor echoes each character once. |
| `bdosexp.a86` and `pcbioexp.a86` at `INITHOOK` | The PC build of `bdos.asm` calls the BIOS services declared in `map80.lib`. Function 10 owns fallback. Function 32 sends user changes to video. |
| `pcfloppy.lib` and `pcbioexp.a86` at `CHK_CACHE` | `cpm80.a86` uses `fdselect`, `fdchs`, `fdread` and `diskio`. Writes finish synchronously. EXP can defer dirty tracks. |
| `pcbioexp.a86` at `CHKCPMPAR`, `HD_CAPACITY` and `CALC_PHYSEC_HDD` | `pchdisk.a86` uses `mount`, `capacity` and `translate` with local label checks and 8080 allocation limits. |

Compare `kernel/boot.a86` and `kernel/loader.a86` byte for byte with EXP's
`commands/dskmaint/bootsect.a86` and `commands/dskmaint/loader.a86`.
Compare the tracked `kernel/pcdisks.lib` with the EXP file generated from
`pcdisks.def`. Run the kernel checks and guest tests above before advancing
the reviewed commit.
