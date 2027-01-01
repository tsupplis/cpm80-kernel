# Building and testing

## Build

| Project | Description |
| --- | --- |
| [cpm86-crossdev](https://github.com/tsupplis/cpm86-crossdev) | Cross-development toolkit for building the kernel, commands and distribution |
| [Intel tools](https://github.com/ogdenpm/intel80tools) | PL/M-80 3.1 compiler and ISIS tools for rebuilding the PL/M commands |
| [pce-286](https://github.com/tsupplis/pce-286) | NEC V20 emulator for interactive boot and regression tests |

Run Make from the repository root in a terminal. The checkout contains the
bootstrap programs and reference systems. No sibling checkout is required.
The build uses GNU Make, Perl, Python 3 for disk packaging, cpmtools and
the cross-development tools above. TNYLPO runs the CP/M assemblers and
linker. PL/M commands run under Thames via `isis`. Set `PLM80DIR` to
the directory containing PL/M-80 3.1 and its overlays if the default
compiler differs.

## Targets and ownership

| Root target | Prerequisite | What it produces or verifies |
| --- | --- | --- |
| `make commands` | Tools, `dev/` and command sources | The 22 command directories build their own programs, HELP80 index and boot components. |
| `make kernel` | `commands` | `kernel/cpm80.sys`, `kernel/cpmboot.sys`, CCP and BDOS binaries and the private disks below. |
| `make` or `make media` | `kernel` | OS and development floppies in `media/` for 320, 720 and 1440 KiB. |
| `make images` | `media` | Copies all six floppies to the root. |
| `make edix.zip` | `commands`, terminal files and documentation | Standalone [EDIX](commands/edix/README.md) kit with EDIX.COM, EDCONF.COM, eight CFG files, README.TXT and LICENSE.MD. |
| `make dist` | `images`, `edix.zip` | The separate editor kit and `disks.zip` with the six disks, system files, launcher, configuration, supporting tools and documentation. |
| `make test` | `kernel` | Runs the kernel, command and integration suites. Requires no release images. |
| `make clean` | None | Removes generated programs, disks, archives, intermediate and test outputs. |

The root orders builds. Each component has `all`, `test` and `clean` and
uses the outputs of its prerequisites. Production files stay beside their
sources. No production binary or release disk takes a test result as input.
`tools/` contains the packaging programs. `media/` owns the disk definitions,
machine configuration and ROM location. Set `PCE_ROM_DIR` if the PCE ROMs
are outside `media/rom/`.

Disk B and the kernel and command builds use `dev/mac80.com` directly.
This local revision of Digital Research MAC 2.0 displays `CP/M MACRO ASSEM 2.1`.
CP/M 2.2 tolerated the duplicate file close that caused an FCB checksum
error on MP/M. MAC80 2.1 replaces the call at 2C8Bh with three NOPs,
keeps the final close at 2CB6h and updates the banner digit at 2CE6h.

DFORM assembles `bootsect.a86` and `loader.a86` in `commands/dform/` and
appends the generated 4,096-byte `boottrk.bin` to the COM file. The media
build and the private kernel disk use those same stages. The release
test compares the first track of the 320 KiB image with `boottrk.bin`.

## Verification

For a complete build and verification from clean outputs, run

```sh
make clean
make
make test
make -C media test
```

For development without building release images, start with `make kernel`.
Run `make test` for the full non-release suite or select one owner below.
The root also checks test names, disallows release disk paths in the guest
suites and compares checksums of the built programs and private disks
before and after testing.

| Target after `make kernel` | Coverage |
| --- | --- |
| `make -C kernel test` | H86 layout and loaded bytes, isolated module builds, and historical CCP and BDOS comparisons against `base/movcpm1.com`. |
| `make -C commands test` | Every command's local test, including the independent DFORM and HDMAINT builds. |
| `make -C commands/ed test` | One local command, here the editor and its backup file. |
| `make -C commands/edix test` | Factory and restored IBM PC regressions, configuration validation, TNYLPO traces, random editing sessions, save checks and a private PCE boot for each terminal profile. |
| `make -C tests test` | Boot and selector, console, batch, printer, serial and GO80/GO86 integration. Run `make -C tests clean` after invoking this subdirectory directly. |

TNYLPO runs 8080 programs that need only CP/M services. PCE runs the
V20 kernel, physical device, disk, selector and warm-restart scenarios.
The Makefiles compile probes, select cases and compare build products.
The Python harnesses create disposable fixtures and interact with emulators.
The kernel layout and HDMAINT payload checks also inspect binary structures.

`kernel/tests/work/` holds three reusable outputs of `make kernel`.
`blank.raw` is the logical 320 KiB disk with boot stages, `os.img` is the
physical-order disk with `cpm80.sys` installed as `CPM.SYS`, and `pce.cfg`
is a copy of the machine configuration. Guests write to private copies.
Tests that select or damage system files start from `blank.raw`.
`make -C kernel clean` removes these reusable inputs.

Component fixtures belong in `tests/` below their owner. The root `tests/`
contains integration cases, probes and shared inputs. Test output goes to
the corresponding `tests/work/`. Parent recipes clean up after success or
failure, including `kernel/tests/work/tmp/`. Run `make -C media test`
after `make` for release readback, three OS/development pair boots and
the 80 KiB RAM run. To boot interactively after `make`, run `./media/cpm80 320`,
`./media/cpm80 720` or `./media/cpm80 1440`.

The kernel Makefile selects the historical or PC build explicitly.
The PC build uses `map80.lib` for guest addresses and `pcio.lib` for
native entry points. The CBIOS passes both disk table addresses on
selection. Its public service stub is shared by V20 and Z80 execution.
The build rejects movement of either service entry or growth of BDOS
into the CCP state bytes.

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
- `tests/test_ports.py` checks the configured printer and serial terminal,
  direct binary transfers in both modes, PIP framing, cancellation and
  absent devices, including batch cancellation and cross-drive cleanup.
  `tests/test_cpmboot.py` checks Ctrl-P and direct LIST against
  the saved printer bytes and the screen.

### Boot and disk tests

The boot tests use `tests/ref/cpm.sys` and `tests/ref/ccpm.sys`. CCP/M-86
tests use 640 KiB of RAM. Use `--cpm86` to try another CP/M-86 image.
The [HDMAINT test](commands/hdmaint/tests/test_hdmaint.py) boots the OS floppy, initializes
disposable disks and cold-boots them at 640 KiB. It covers both physical
units, all three allocation sizes, a foreign partition above the 16-bit
sector boundary, cancellation, invalid media and both selector choices.
It also cold-boots a cylinder-zero volume after a boot refresh and tests
adjacent foreign partitions against a one-sector overlap.
The tests compare disk bytes across boot refresh, MBR renewal, manual
relocation and rejected operations. A disposable diagnostic build routes
VOLUME calls through `commands/hdmaint/tests/hdfail.asm` to simulate failed writes. It
cold-boots a remapped directory after a data zone and spare fail. It also
checks recovery after loader, MBR bootstrap, activation and label writes. Only the
unused spare may change after a failed label update. The shipped command
has no fault injection.

The BIOS completes every 128-byte write synchronously. Consecutive
writes can share a 512-byte sector fill. Changing direction forces a
fresh read for verification. The sector buffer reuses the 512 bytes
of cold-start code and messages at offset 2500h after startup.

Floppy reads can fill a track. On a hard disk, a sequential read beyond
the cached sector can fetch up to eight sectors into the same optional
buffer at physical 5000h. This requires at least 88 KiB. HDCHS validates
each sector and the transfer stops at a physical discontinuity or track
boundary. Low-memory systems and failed read-ahead use single-sector
reads. The 80 KiB minimum and TPA are unchanged.

The floppy PIP test checks for one initial read and four writes.
HDCHECK verifies this sequence on cylinder 3 of disposable C: and reads
the whole track back. The trace must show a fresh read of the written
sector and two eight-sector reads for the remaining 64 records.

DIRTEST checks Search First and Search Next across directory records,
including a name with attribute bits. It temporarily hooks SETTRK,
SETSEC, SETDMA, READ, WRITE and SECTRAN while creating, writing and
closing a file through BDOS. It restores all six jumps before returning.

Validation and SELDSK must also agree on checksum-correct malformed labels.
HDCHECK selects C once, validates D, and repeats both probes with damaged
disk labels while continuing to read C without reselecting it. A raw write
to D must preserve C's translation. A subsequent raw write to C must
force SELDSK to read and reject the damaged label. HDCHECK writes to
cylinder 31 on both disposable test images, outside their partitions.

The separate optional hard-disk interchange test takes a CP/M-86 pip.cmd and a DR hard-disk image.
The image must have a bootable, active DR partition. When its volume is larger than
8 MiB, the test also boots CP/M-80 from it and copies a file above 8 MiB.

```sh
make kernel
make -C tests all
TMPDIR="$PWD/tests/work" python3 -B tests/test_cpmboot.py --boot direct86 --cpm86 "$CPM86_SYS"
TMPDIR="$PWD/tests/work" python3 -B tests/test_cpmboot.py --hard "$CPM86_HD_IMAGE" --cpm86 "$CPM86_SYS" --pip86 "$CPM86_PIP"
make -C tests clean
```

## GO80 and GO86 warm restarts

`make test` runs the warm restarts in `tests/Makefile` using the local
reference systems. The command targets `make -C commands/go80 test` and
`make -C commands/go86 test` check the CMD header and the unsupported-host
response respectively. The GO80 integration tests use `tests/ref/cpm.sys`
by default. The emulator harness accepts `--cpm86 FILE` for another single-user PC build.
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
| `lineedit.lib` from `le_edit` through `rl_copy` | `lineedit.a86` uses the same editing algorithm. Check `ed_put`, `ed_stored` and `ed_prev` together. CP/M-80 redraws from the first changed byte (`ed_redraw` takes it in CX) and switches the cursor off for a repaint or a move of several cells; EXP still redraws the whole line. Keyboard translation lives in `pcvideo.a86`. LIST shares the screen, so the editor echoes each character once. |
| `bdosexp.a86` and `pcbioexp.a86` at `INITHOOK` | The PC build of `bdos.asm` calls the BIOS services declared in `map80.lib`. Function 10 owns fallback. Function 32 sends user changes to video. |
| `pcfloppy.lib` and `pcbioexp.a86` at `CHK_CACHE` | `cpm80.a86` uses `fdselect`, `fdchs`, `getrec` and `diskio`. Writes finish synchronously. EXP can defer dirty tracks. |
| `pcbioexp.a86` at `CHKCPMPAR`, `HD_CAPACITY` and `CALC_PHYSEC_HDD` | `pchdisk.a86` uses `mount`, `capacity` and `translate` with local label checks and 8080 allocation limits. |

Compare `commands/dform/bootsect.a86` and `commands/dform/loader.a86` byte for byte with EXP's
`commands/dskmaint/bootsect.a86` and `commands/dskmaint/loader.a86`.
Compare the tracked `kernel/pcdisks.lib` with the EXP file generated from
`pcdisks.def`. Run the kernel checks and guest tests above before advancing
the reviewed commit.
