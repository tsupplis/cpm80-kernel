# CP/M-80 kernel: MORE, PROFILE.SUB, CCP address impact, CPMBOOT

## Overview

Five sub-tasks, each independent and reviewable on its own:

1. New PL/M command `more`.
2. CCP runs `submit profile.sub` on cold boot only.
3. Impact analysis and re-verification of the `xsub` and `runz80` addresses. This is the follow-up to sub-task 2.
4. `cpmboot.sys` supports `ccpm86.sys` as an alternative to `cpm86.sys` (`ccpm86.sys` has priority), and checks the CPU.
5. `cpm80.sys` shows "Press a key to reboot" when the CPU is not a V20/V30.

**Execution order: 1, 2, 4, 5, 3.** Sub-tasks 4 and 5 come before sub-task 3, as requested. Sub-task 2 stays ahead of them, because sub-task 3 is its follow-up. The CCP has only 7 bytes free, so the kernel-side growth (`map80.lib`, the CCP slot size and the BDOS offset) moves into sub-task 2. Sub-task 3 is then the adaptation and verification of `xsub`, `runz80` and the tests. Between sub-tasks 2 and 3, `xsub` and `runz80` still hold the old addresses and are not expected to work.

Conventions to follow (from the existing code):
- Every command has its own directory, makefile (`all`, `check`, `clean`) and `test/` script. Outputs sit beside the sources.
- PL/M commands build through `isis`, PL/M-80 3.1, `link`, `locate`, `objhex` and `HEXCOM`. They keep a local `cpmio.asm`, as [`commands/edix`](commands/edix/Makefile) does, so no command depends on another command's files.
- Assembly is tab-indented with lower-case mnemonics and a short comment above each block. PL/M uses 4-space indents and a header comment per procedure.
- PCE tests reuse the helpers in [`tests/cpmboot.py`](tests/cpmboot.py) and run on disposable image copies.

## Decisions (confirmed by the user)

- **CPMBOOT behaviour matrix (sub-tasks 4 and 5).**

  | Machine | Files present | Result |
  | --- | --- | --- |
  | V20/V30 | any | Current behaviour (menu when both kernels exist). `ccpm86.sys` replaces `cpm86.sys` as the CP/M-86 choice when present. |
  | Not V20/V30 | `ccpm86.sys` or `cpm86.sys` | CP/M-86 boots directly. No question, because it is the only acceptable option. |
  | Not V20/V30 | only `cpm80.sys` | `Cannot boot CP/M-80, invalid CPU.` and `Press a key to reboot.` on a second line`` |
  | any | none of the three | `Cannot find CP/M system files, press a key to reboot.` |
  | `cpm80.sys` booted directly as `cpm.sys` | not V20/V30 | `Cannot boot CP/M-80, invalid CPU.` and `Press a key to reboot.` on a second line`` |

  Whenever a reboot is proposed, the message states the reason first. This replaces the old "Missing ..." message.
- **CCP growth.** The CCP grows down by 256 bytes to get more space. Its start becomes `0E100h` and its size 900h. The BDOS address (`0EA00h`) does not change, so neither do the BIOS address and the TPA size.
- **No `Z802` bump.** The signature stays as it is. Only the comment mentioning E200h changes.
- **`more` behaviour.** The waiting line is `[more]`. Ctrl-C, q or Q quits and any other key continues.
- **V20/V30/uPD9002 check.** Reuse the snippet at [`cpm80.a86`](kernel/cpm80.a86:40) as a local copy: `mov ax,0f0fh`, `db 0d5h,10h` (AAD base 16 on Intel, base 10 on NEC) and `cmp al,0ffh`. AL=0FFh means an Intel CPU, so it is not a V20/V30.

## Sub-task 1: `more` command

**Intent:** a pager for text files on the 80x24 VT52 console, written in PL/M and structured like `edix`.

**Expected outcomes:**
- `MORE [d:]file` shows the file one screen at a time and waits for a key at each page.
- It exits at end of file or on quit.
- It is on the OS disk and documented.

**Todo:**
1. Create `commands/more/` with `more.plm`, a local `cpmio.asm` and a `Makefile` copied from edix, with names changed.
2. Page logic:
   - 23 text rows, then the waiting line `[more]`.
   - Rows wrap at column 80.
   - At `[more]`, Ctrl-C, q or Q quits and any other key continues. The `[more]` text is erased before the next page.
   - Use direct console I/O (function 6), as edix does.
3. Add `more` to `SUBDIRS` in [`commands/Makefile`](commands/Makefile) and to `OS_CMDS` in [`media/Makefile`](media/Makefile). `media/Makefile` builds the 320, 720 and 1440 KB OS images from `OS_CMDS`, so one entry puts `more.com` on all three formats. The root `Makefile` no longer has `OS_CMDS`.
4. Add a `///MORE` topic to [`commands/help80/help.dat`](commands/help80/help.dat) and a row to the README tools table. The help80 test call moved from the root `Makefile` to the `check` target of [`commands/help80/Makefile`](commands/help80/Makefile), which has its own `TOPICS` list that includes `more`.
5. Add a `check` target to `commands/more/Makefile` that runs `more.com` under `tnylpo -b`, like `cls` and `ver80`: a first page of 23 rows with `[more]`, any key continues, `q`, `Q` and Ctrl-C quit, a wrapped line takes two rows, and a missing file prints `File not found`.
6. `more` is on all three OS formats through `OS_CMDS` in `media/Makefile`. No per-format test is needed.

**Relevant context:** [`commands/edix/`](commands/edix/), [`commands/edix/test/check.py`](commands/edix/test/check.py), [`commands/help80/help.dat`](commands/help80/help.dat).

**Status:** [x] done

## Sub-task 2: CCP runs `submit profile.sub` on cold boot

**Intent:** on cold boot only, if `profile.sub` exists on the boot disk and no `$$$.sub` exists, the CCP starts with `submit profile.sub` as its initial command.

**Expected outcomes:**
- Cold boot with `profile.sub` and no `$$$.sub` runs the profile.
- Cold boot without `profile.sub` is unchanged.
- Cold boot with a pending `$$$.sub` runs that batch and ignores the profile.
- Warm boots never re-run the profile, including after the batch finishes.

**Todo:**
1. Cold/warm detection:
   - The CCP image is restored from the native copy on every warm boot, so a flag inside the CCP is lost.
   - Use a byte outside the restored range, following the precedent of `qdrive` at `biobase-1` in [`map80.lib`](kernel/map80.lib).
   - The BIOS cold path sets it and the CCP consumes it.
   - Choose its address so it is not covered by the warm-boot copy or by BDOS state, as the `ds qdrive-$` guard in [`bdos.asm`](kernel/bdos.asm) does.
2. In `ccpstart` ([`ccp.asm`](kernel/ccp.asm)):
   - After `initialize` returns the `$$$` flag and the boot disk is selected, test the cold flag.
   - If it is set and there is no `$$$.sub`, search for `PROFILE.SUB` in the current user area.
   - If it exists, preload `combuf` and `comlen` with `SUBMIT PROFILE.SUB` and enter at `ccp0`, the existing initial-command path.
   - Clear the flag in every case.
3. The CCP has 7 bytes free, so this needs the 256-byte growth, done here on the kernel side:
   - [`map80.lib`](kernel/map80.lib): `ccpbase` becomes `0E100h` and `dosbase` is defined explicitly as `0EA00h`.
   - [`kernel/Makefile`](kernel/Makefile): the `ccp80.bin` slot goes from 2048 to 2304 bytes.
   - [`bdos.asm`](kernel/bdos.asm) and [`ccp.asm`](kernel/ccp.asm): the BDOS offset in the relocated build goes from 800h to 900h.
   - The rest of the impact (`xsub`, `runz80`, tests, docs) is sub-task 3.
4. Add PCE test cases to `tests/cpmboot.py`:
   - Profile present.
   - Profile absent.
   - `$$$.sub` pre-seeded.
   - A warm boot after the profile completes.

**Relevant context:** [`kernel/ccp.asm`](kernel/ccp.asm) (`ccpstart` at line 451, `initialize` at line 121), [`kernel/v20bios.asm`](kernel/v20bios.asm) (`cold` and `warm`), [`kernel/cpm80.a86`](kernel/cpm80.a86) (`warmcall`).

**Status:** [ ] pending

## Sub-task 3: CCP address impact and re-verification

**Intent:** make the +256-byte CCP growth, done on the kernel side in sub-task 2, safe for everything that hardcodes CCP addresses, and prove it. It runs after sub-tasks 4 and 5.

**Impact analysis** (all grounded in the current sources):

| Item | Location | Impact |
| --- | --- | --- |
| `ccpbase`, `dosbase` | [`map80.lib`](kernel/map80.lib) | `ccpbase` becomes `0E100h`. `dosbase` must stay `0EA00h`, so define it explicitly instead of `ccpbase+0800h`. The comment about the two 512-byte HD allocation vectors must still hold. |
| CCP slot size | [`kernel/Makefile`](kernel/Makefile) | `ccp80.bin` slot goes from 2048 to 2304. `ccp.bin` stays 2048, because `make check` compares it with the original `movcpm1.com`. |
| BDOS bias | [`bdos.asm`](kernel/bdos.asm) and [`ccp.asm`](kernel/ccp.asm) | `org $+0800h` and `bdosl equ $+800h` assume BDOS is 800h above the CCP. The standalone build must use 900h. |
| Cold copy and warm restore | [`cpm80.a86`](kernel/cpm80.a86) | Lengths derive from `ccpbase` and `dosbase`, so they follow automatically. Verify the total image still ends below the `2500h` native entry. |
| `xsub` | [`xsub0.asm`](commands/xsub/xsub0.asm), `ccplen equ 0800h` | Must become `0900h`. The relocation page is computed from the BDOS entry minus the CCP pages. `xsub.com` has a SHA-256 in its `check` target, which must be regenerated. |
| `runz80` | [`runz80.asm`](commands/runz80/runz80.asm), `work equ 0E200h` | Must become `0E100h`, and the header comment updated. `sp=0EA00h` is unchanged. |
| ABI signature | [`v20bios.asm`](kernel/v20bios.asm) and `runz80.asm` | The signature stays `Z802`. Only the comment that says the CCP is at E200h changes. |
| Z80 core | [`zcore.a86`](kernel/zcore.a86) | Uses `dosbase-2`, which is unchanged. |
| Tests | [`tests/cpmboot.py`](tests/cpmboot.py) | `BDOS Address (0xEA00)`, `BIOS Address (0xF800)` and `TPA Size (58.2K)` should be unchanged. |
| Docs | [`README.md`](README.md) | Check the memory statements. |

**Expected outcomes:**
- `xsub`, `runz80`, the kernel and the tests all agree on the new addresses.
- `make check` passes.
- `python3 tests/cpmboot.py`, `--media`, `--dform` and `python3 commands/runz80/test/runz80.py` pass.

**Todo:**
1. Apply the changes from the table. The kernel-side rows (`map80.lib`, slot size, BDOS bias) are already done in sub-task 2. Check them here.
2. Add a build-time check, in the style of the existing `awk` checks in [`kernel/Makefile`](kernel/Makefile), so a future CCP move breaks the build instead of `xsub` or `runz80`.
3. Add an XSUB scenario to a PCE test. A `.sub` file feeds a function-10 reader such as [`tests/edit80.asm`](tests/edit80.asm). This proves the relocation under the new layout.
4. Run the full verification from [`BUILD.md`](BUILD.md).

**Status:** [ ] pending

## Sub-task 4: `cpmboot.sys` ccpm86 support and CPU check

**Intent:** let the selector load `ccpm86.sys` as an alternative to `cpm86.sys`, make it CPU-aware, and replace its dead ends with a reboot prompt that gives the reason, following the matrix in the decisions.

**Expected outcomes:**
- `ccpm86.sys` or `cpm86.sys` is the CP/M-86 choice. It is one or the other, and `ccpm86.sys` has priority if both exist.
- On a V20/V30, the current floppy and hard-disk behaviour is kept, with that substitution.
- Not a V20/V30 with a CP/M-86 system present: it boots directly, with no menu.
- Not a V20/V30 with only `cpm80.sys`: `Cannot boot CP/M-80, invalid CPU.` and `Press a key to reboot.` on a second line``
- No system file at all: `Cannot find CP/M system files, press a key to reboot.`

**Todo:**
1. In [`cpmboot.a86`](kernel/cpmboot.a86), add the `CCPM86 SYS` name and loading message. Extend the probing in `fdprobe` and the hard-disk equivalent so a found `ccpm86.sys` takes the CP/M-86 slot of the `present` bits. Update the header comment.
2. Add a V20/V30 test as a short local routine, copied from the snippet at [`cpm80.a86`](kernel/cpm80.a86:40). The two kernels share no code and no shared file is added. If a shared file seems necessary, ask first.
3. Use the result in `choose`: not V20/V30 and CP/M-86 present means `boot86`. Not V20/V30 and only CP/M-80 present means the invalid-CPU message.
4. Replace the `missing` message and its `fatal` path (the dead-end `halt` loop) with a routine that prints the reason, waits for a key (INT 16h) and reboots (INT 19h). The floppy `trysys`/`fdload` and `hdload` failures also reach it. Messages like `badimage` and `msgread` stay as they are, because they were not part of the request.
5. Update [`tests/cpmboot.py`](tests/cpmboot.py):
   - Add `ccpm86` only, both CP/M-86 systems, and `ccpm86` with `cpm80` cases.
   - Add 8088 cases through the generated PCE config (`cpu { model=... }`): CP/M-86 present boots directly, and only `cpm80` shows the invalid-CPU message.
   - The `neither file` case now expects the new reboot message instead of `Missing CPM80.SYS and CPM86.SYS`.
6. Update the README boot section.

**Status:** [ ] pending

## Sub-task 5: `cpm80.sys` CPU check

**Intent:** when `cpm80.sys` is booted directly on a non-V20/V30, show `Cannot boot CP/M-80, invalid CPU.` and `Press a key to reboot.` on a second line``, where today [`cpm80.a86`](kernel/cpm80.a86:44) prints `CP/M-80 requires a NEC V20/V30.` and halts.

**Todo:**
1. Change the `nocpu` message and replace the halt reached from `stop` with a key wait (INT 16h) and reboot (INT 19h). The routine lives in `cpm80.a86`, with no code shared with `cpmboot.a86`. The other `stop` user, `nomem`, is not part of the request, so I'll ask before changing it.
2. Add a direct-boot case on an 8088 config to `tests/cpmboot.py`.

**Status:** [ ] pending
