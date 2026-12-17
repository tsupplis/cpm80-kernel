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

The makefiles use GNU Make and Perl. CP/M assemblers and the linker run under TNYLPO. PL/M commands run under Thames via `isis`. If its default compiler differs, set `PLM80DIR` to the directory containing PL/M-80 3.1 and its overlays.

`make images` copies the six release floppies from `media/` to the root. `make dist` also creates `disks.zip`.

Disk B and the kernel and command builds use `dev/mac80.com` directly.
This local revision of Digital Research MAC 2.0 displays `CP/M MACRO ASSEM 2.1`.
CP/M 2.2 tolerated the duplicate file close that caused an FCB checksum
error on MP/M. MAC80 2.1 replaces the call at 2C8Bh with three NOPs,
keeps the final close at 2CB6h and updates the banner digit at 2CE6h.

DFORM embeds its own 4096-byte `commands/dform/boottrk.dat`. The top-level build
checks it against the first track of the 320 KiB image. After a boot-stage
change, verify the rebuilt stages, then refresh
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
The 8080 builds also get the project's MAC assembler. HDMAINT builds its own MBR,
partition boot and loader from the sources in its command directory. The tests
compare the resulting files byte for byte with the integrated build.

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
python3 tests/ports.py
python3 tests/edpip.py
python3 tests/go80.py
python3 tests/go86.py
python3 tests/cpmboot.py --media
python3 tests/cpmboot.py --dform
python3 tests/hdmaint.py
python3 commands/runz80/test/runz80.py
```

### Character devices

`kernel/pcports.a86` occupies the native slot from 1900h to 1AFFh,
between the cold-start copy and PCWARM. It uses the ROM device table
for LPT1 and COM1. The dispatcher and the native editor use the entries
declared in `pcio.lib`. Both execution modes use the same BIOS vectors.
The CBIOS, CCP and BDOS bases and the guest TPA are unchanged.

- BDOS 5 and 4 use LIST and PUNCH. Failed output reports the device and
  sets the command failure flag before warm boot. A printer error during
  Ctrl-P echo disables copying and lets the user continue editing. BIOS LISTST returns FFh for ready.
- Native service 7 waits for input. Service 39h fetches the byte separately
  because the native gate returns only AL. BDOS 3 returns the byte in A
  and L with H zero. On cancellation or error it returns HL = FF1Ah so
  byte-only clients see EOF and PIP can discard its own partial file.
- Private PC BDOS function 43 marks the current command as failed.
  On warm boot the CCP consumes the flag once and cancels only a previously
  active queue, using its saved drive and owner. PIP still owns its scratch
  file. The BDOS and BIOS never manipulate the queue file themselves.
- `tests/ports.py` checks the configured printer and serial terminal,
  direct binary transfers in both modes, PIP framing, cancellation and
  absent devices, including batch cancellation and cross-drive cleanup.
  `tests/cpmboot.py` checks Ctrl-P and direct LIST against
  the saved printer bytes and the screen.

### Boot and disk tests

The boot tests use `media/ref/cpm.sys` and `media/ref/ccpm.sys`. CCP/M-86
tests use 640 KiB of RAM. Use `--cpm86` to try another CP/M-86 image.
The [HDMAINT test](tests/hdmaint.py) boots the OS floppy, initializes
disposable disks and cold-boots them at 640 KiB. It covers both physical
units, all three allocation sizes, a foreign partition above the 16-bit
sector boundary, cancellation, invalid media and both selector choices.
It also cold-boots a cylinder-zero volume after a boot refresh and tests
adjacent foreign partitions against a one-sector overlap.
The tests compare disk bytes across boot refresh, MBR renewal, manual
relocation and rejected operations. A disposable diagnostic build routes
VOLUME calls through `tests/hdfail.asm` to simulate failed writes. It
cold-boots a remapped directory after a data zone and spare fail. It also
checks recovery after loader, MBR bootstrap, activation and label writes. Only the
unused spare may change after a failed label update. The shipped command
has no fault injection.

Validation and SELDSK must also agree on checksum-correct malformed labels.
HDCHECK selects C once, validates D, and repeats both probes with damaged
disk labels while continuing to read C without reselecting it. A raw write
to D must preserve C's translation. A subsequent raw write to C must
force SELDSK to read and reject the damaged label. HDCHECK writes to
cylinder 31 on both disposable test images, outside their partitions.

The separate optional hard-disk interchange test takes a CP/M-86 pip.cmd and a DR hard-disk image.
The image must be bootable (created by HDMAINT). When its volume is larger than
8 MiB, the test also boots CP/M-80 from it and copies a file above 8 MiB.

```sh
python3 tests/cpmboot.py --cpm86 "$CPM86_SYS"
python3 tests/cpmboot.py --hard "$CPM86_HD_IMAGE" --cpm86 "$CPM86_SYS" --pip86 "$CPM86_PIP"
```

## GO80 and GO86 warm restarts

Build with `make -C kernel cpmboot.sys cpm80.sys` and
`make -C commands/go80 check`, then `make -C commands/go86 check`.
The GO80 tests use the local reference
image by default. Pass `--cpm86 FILE` for another single-user PC build.
They exercise a floppy warm boot, RAM disk confirmation, interrupt vector
initialization, and a C: request when the BIOS boots A:. The synthetic
hard disk has no bootstrap. Test an actual hard-disk restart separately.

GO80 reads both system files in user 0 of the current drive, checking
the absolute CODE groups, record counts, CP/M-80 CBIOS and entry, and
the CPMBOOT1 identifier at selector CODE:2502h. These are structural
checks. There is no checksum for an ordinary CP/M-80 system image.
Reading both files normally displaces the PC BIOS write-back cache.
If DSK_DIRTY is still set at handoff, GO80 cancels the restart.
On cancellation, WBOOT would discard a pending write. On a supported
physical drive GO80 first uses BDOS 50 to read through the BIOS cache,
starting at the first directory track. If the cache stays dirty after
two tracks, GO80 asks the user to retry. BDOS 13 discards floppy writes
and function 48 is a no-op on these PC BIOSes. An ignored I/O error
cannot be detected reliably once the BIOS has cleared the dirty flag.

The M: prompt tests change one cached byte in PCE and mark the track
dirty. For both answers they compare the entire disposable floppy
against the expected image after GO80 returns to the prompt.

GO86 requires CP/M-80 2.2, the DF32 and Z802 gates, and a positive
response to CALLN 82h function 3Bh. It reads both files from user 0 on
the current drive and checks the CODE group, length, CP/M-86 BIOS jump
table and selector tag `CPMBOOT1GO86`. The CP/M-80 BIOS completes writes
synchronously. Function 3Bh saves the selected ROM drive and returns via
IRET. GO86 executes RETEM to complete the kernel's BRKEM before restarting.
Resetting inside CALLN left PCE unable to start another 8080 program.
The round-trip tests run VER80.COM in CP/M-816 before returning via GO80.
One case sets the attribute bits on both kernel names with CCPM86.SYS
also installed. The selector ignores those bits and still requires user 0.

With interrupts disabled, the native code writes eight bytes at 0000:9000, outside
the boot sector, selector and loader work areas. The format is ASCII
`CPM1`, choice (01h for CPM80.SYS or 02h for CPM86.SYS), physical BIOS
drive, then the bitwise complements of the choice and drive. The code
sets 0040:0072 to 1234h and jumps to FFFF:0000.
On entry the selector clears a signed request before checking the
complement, drive and choice. It honors the request only if the requested
file is present. Missing or invalid requests leave normal selection intact.
This requires a BIOS that preserves the request through warm POST.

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
