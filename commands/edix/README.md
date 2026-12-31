# EDIX

EDIX is a PL/M-80 full-screen editor for CP/M-80. Its 80-column display
has 23 text rows and a status line with the file name, a `*` for
unsaved edits and the last message.

Run `EDIX filename` with one unambiguous 8.3 name, optionally prefixed
by a drive letter as in `EDIX A:NOTES.TXT`. A missing file starts an empty
buffer. EDIX rejects names shortened by the command processor, extra
arguments, wildcards and the reserved extensions `.$$$` and `.$$B`.

## Configuring a terminal

The factory profile is the IBM PC CP/M-86 VT52 console. EDIX starts
without any configuration files. From the project root, `make edix.zip`
produces a separate editor kit. `make dist` also includes this step. The
OS disks continue to carry only EDIX.COM from this directory.

Copy EDIX.COM, EDCONF.COM and the chosen CFG file to a writable CP/M
disk. List the current bindings, change the profile and list it again.

```text
EDCONF EDIX.COM
EDCONF EDIX.COM VT100.CFG
EDCONF EDIX.COM
```

Press Space for the next page or Esc to stop. Use `EDCONF EDIX.COM /L`
for an uninterrupted listing in CFG format. To restore the original
profile, run `EDCONF EDIX.COM IBMPC.CFG`.

EDCONF checks the `EDIX-T02` signature and applies the supplied CFG in
place. It creates no other files and needs no spare disk blocks. The four writes are
separate. If interrupted, copy EDIX.COM from the kit and reapply the
profile. The document-save procedure described below belongs to EDIX.

| File | Console | Details |
| --- | --- | --- |
| [IBMPC.CFG](ibmpc.cfg) | IBM PC CP/M-86 VT52 | Factory bindings described below. |
| [VT52.CFG](vt52.cfg) | [DEC VT52](https://vt100.net/dec/ek-vt5x-op-001.pdf#page=28) | Alternate keypad, no reverse video. |
| [VT100.CFG](vt100.cfg) | [DEC VT100](https://vt100.net/dec/ek-vt100-tm-002.pdf) | ANSI mode, normal and application cursor keys. |
| [ANSI.CFG](ansi.cfg) | [ANSI/xterm](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html) | Adds editing keys, cursor visibility and line insert/delete. |
| [ADM3A.CFG](adm3a.cfg) | [ADM-3A](https://www.bitsavers.org/www.computer.museum.uq.edu.au/pdf/DP-104%20ADM-3A%20Operators%20Manual.pdf#page=50) | Enable cursor addressing. EDIX blanks unused columns with spaces. |
| [H19.CFG](h19.cfg) | [Heath H19](https://sebhc.github.io/sebhc/documentation/supplemental/Stans_Programming_Aids.pdf#page=3) | Heath mode. Cursor visibility codes differ from the PC. |
| [TVI925.CFG](tvi925.cfg) | [TeleVideo 925](https://bitsavers.org/pdf/televideo/925/B300013-001B_Televideo_925_Operators_Manual_May82.pdf#page=24) | F1, F2 and F3 for Help, Save and Quit. |
| [KAYPRO.CFG](kaypro.cfg) | [Kaypro II](https://www.bitsavers.org/pdf/kaypro/Kaypro_II_Dealer_Reference_Manual_1982.pdf#page=29) | Original Kaypro screen and cursor controls. |

[README.TXT](readme.txt) describes the keypad layout, alternate control
keys and file grammar. The distributed profiles are ASCII with CRLF and
a final Ctrl-Z. EDCONF also accepts Unix LF. Disable software flow control
or rebind Save and Quit if the connection intercepts Ctrl-S and Ctrl-Q.
The wait for multibyte keys uses BDOS polls, so adjust `WAIT` for the
actual link speed. EDIX cannot distinguish keys sending the same bytes.
The optional `IGNORE` binding consumes a whole unused key sequence.

## Building and testing

Local `make` builds EDIX.COM and EDCONF.COM with the same PL/M-80
compiler and CP/M adapter. The Makefile uses `awk` to omit the `/* IF CPM86 */`
through `/* ENDIF */` blocks from a temporary `ed80.plm`, preserving source
line numbers. This keeps 86-specific exact file lengths in the shared
source. PL/M-80 3.1 emits code even for a constant false condition.

[EDTERM.DEF](edterm.def) defines the shared on-disk contract. A three-byte
entry jump precedes a 496-byte profile starting with `EDIX-T02`. The
table holds the name, wait count, 12 length-prefixed screen sequences
and a packed list of action bindings. Use the editor and configurator
from the same kit.

[ENTRY.ASM](entry.asm) jumps to [CPMIO.ASM](cpmio.asm), linked last.
Before PL/M initializes its stack or variables, the adapter checks
that the BDOS entry address exceeds the end of static storage. EDIX
uses the space between them for its text and clipboard. EDCONF uses
fixed buffers. Both programs report `Not enough memory` if the
check fails.

EDCONF reads records 0 through 3 with BDOS 33 and checks `EDIX-T02`
at byte offset 3. It validates the supplied CFG and writes the four
records back with BDOS 34. Only bytes 11 through 498 may change.
A new CFG can replace a damaged profile. Listing validates the existing
profile before displaying it. Neither operation reads the rest of the COM.

The optional `make -f Makefile.cpm86 test` builds and inspects EDIX.CMD.
Its intermediates live in `build86/`, separate from the PL/M-80 files.
Use `make -f Makefile.cpm86 clean` to remove the 86 build.

After `make kernel` at the project root, run `make -C commands/edix test`.
TNYLPO checks screen bytes, key bindings, parser errors and disk contents.
[test_sessions.py](tests/test_sessions.py) runs 400 random editing sessions and
compares the screen, cursor and saved text with an independent model. It takes
a first seed and a count, so a reported session can be repeated alone.
EDCONF runs with an 18 KiB emulated system for the profile checks.
[LIMIT.ASM](tests/limit.asm) lowers the TPA ceiling for private copies of
both programs. A memory dump verifies that they reject insufficient
space before using the PL/M stack or variables.
Its line console translates Ctrl-J to Return, so the four Ctrl-J bindings
are exercised in PCE. Each profile is installed again in a separate
CP/M-80 guest and checked by reading back the editor and saved
text. Only IBM PC screen layout is verified in PCE. Both the factory
editor and an editor restored from VT100 to IBMPC run the full IBM PC
display and guest suites. All guest disks are private copies.

## IBM PC keyboard

Keys are read raw through BDOS function 6, so control keys reach the editor
and nothing is echoed by the system. **Ctrl-L** opens Help. Press any
key to return to the same selection and cursor position.

### Movement

| Key | Action |
| --- | --- |
| Left / Right | One character left or right. |
| Up / Down | Move one display row. The preferred column survives short lines. |
| Home | Start of the file line. |
| End (sent as Ctrl-Z) | End of the file line. |
| Page Up | Up 23 rows. |
| Page Down (sent as Ctrl-J) | Down 23 rows. |

The cursor keys arrive as VT52 escape pairs (`ESC A`/`B`/`C`/`D`, `ESC H`
for Home, `ESC I` for Page Up), as sent by the PC console. Long lines wrap at
column 80, and tabs are shown to 8-column stops.

While more keys are waiting, EDIX skips up to 10 consecutive screen updates
so a held key does not run on after its release.

### Editing

| Key | Action |
| --- | --- |
| Printable characters | Insert at the cursor. |
| Enter (Ctrl-M) | Insert a line break. |
| Tab (Ctrl-I) | Insert a tab character. |
| Backspace (Ctrl-H) | Delete the character before the cursor. |
| Delete (7Fh) | Delete the character at the cursor. |

Insert (`ESC L`) is ignored. Characters that cannot be displayed (control
codes, 7Fh and above) are drawn as `?`.

### Selection and clipboard

| Key | Action |
| --- | --- |
| Ctrl-B | Start selecting at the cursor. Press Ctrl-B again or Esc to cancel. |
| Ctrl-C | Copy the selection to the clipboard. |
| Ctrl-X | Cut the selection to the clipboard. |
| Ctrl-V | Paste the clipboard at the cursor. |

While a selection is active the movement keys extend it, and the selected
text is shown in reverse video. Typing, Enter, Tab, Backspace/Delete and Ctrl-V
replace or delete the selection. Copy, cut and any replacement end the
selection. The clipboard is held in the same memory as the text, so the text
and clipboard together must fit in the free space. A full buffer reports
`Buffer full` or `Clipboard full`.

### Search

| Key | Action |
| --- | --- |
| Ctrl-F | Prompt for a search string on the status line and search forward. |
| Ctrl-D | Start Find ignoring case, even after an exact search. |
| Ctrl-N | Repeat the search forward. |
| Ctrl-P | Repeat the search backward. |

Enter accepts up to **16 characters**. Empty input reuses the previous
pattern. Backspace edits the pattern. A longer entry displays `Max 16`
and is discarded through Enter, Esc or Ctrl-Q. Its prefix cannot select
text and the excess characters stay out of the document.

Matching initially ignores case. Ctrl-S in Find toggles case sensitivity.
Esc or Ctrl-Q cancels without changing the last accepted pattern or its
case setting. The PC console queues VT52 pairs together, so EDIX can
distinguish a bare Esc from a cursor key by polling for the second byte.
Cursor keys in Find are ignored.

Searches wrap around the ends of the file and say `Wrapped`. A match
becomes the selection, so typing replaces it.

### File and exit

| Key | Action |
| --- | --- |
| Ctrl-S | Save. Does nothing if an existing file is unchanged. A new file is created even when empty. |
| Ctrl-Q | Quit. With unsaved edits, press Ctrl-Q a second time to discard them. |

Saving writes a `.$$$` file first and renames the previous version to `.$$B`
until the new file is in place. That copy is then deleted. Files with these
extensions left by an interrupted save are replaced, so EDIX does not open
them for editing. A `.BAK` file is never touched. The disk needs room for both
versions during the save.

EDIX preserves an unterminated final line and retains the SYS and user
attribute bits on replacement. After any refused or failed save the text
stays in memory.

| Message | Meaning |
| --- | --- |
| `No changes` | The file is already saved. |
| `File exists - Ctrl-S replaces` | A new document's name has since appeared on the disk. Press Ctrl-S again to replace that file. |
| `Read-only file` | The document has the R/O attribute. |
| `Scratch file is read-only` | A leftover `.$$$` or `.$$B` file has the R/O attribute. |
| `Disk changed or read-only` | BDOS has write-protected the drive. |
| `Saved; backup retained` | The new file is in place and the previous version remains as `.$$B`. |

EDIX does not check whether another program changed the file since it was opened.
