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

## Verification

Run these checks after `make images`. They use the included media tools,
disk definitions and PCE config, and the same ROMs as the visual launcher.
All guest writes go to disposable copies.

```sh
python3 tests/cpmboot.py
python3 tests/cpmboot.py --media
python3 tests/cpmboot.py --dform
python3 commands/runz80/test/runz80.py
```

For interoperability tests, supply your own CP/M-86 system file. The
hard-disk test also uses your CP/M-86 pip.cmd and an existing DR hard-disk image.
The image must be bootable (created by HDMAINT). When its volume is larger than
8 MiB, the test also boots CP/M-80 from it and copies a file above 8 MiB.

```sh
python3 tests/cpmboot.py --cpm86 "$CPM86_SYS"
python3 tests/cpmboot.py --hard "$CPM86_HD_IMAGE" --cpm86 "$CPM86_SYS" --pip86 "$CPM86_PIP"
```
