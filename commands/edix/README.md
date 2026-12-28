# EDIX

EDIX is a PL/M-80 full-screen editor for CP/M-80. Its 80-column VT52
display has 23 text rows and a status line with the file name, a `*` for
unsaved edits and the last message.

Run `EDIX filename` with one unambiguous 8.3 name, optionally prefixed
by a drive letter as in `EDIX A:NOTES.TXT`. A missing file starts an empty
buffer. EDIX rejects names shortened by the command processor, extra
arguments, wildcards and the reserved extensions `.BAK` and `.$$$`.

Build with `make`. The Makefile uses `awk` to omit the `/* IF CPM86 */`
through `/* ENDIF */` blocks from a temporary `ed80.plm`, preserving source
line numbers. This keeps 86-specific exact file lengths in the shared
source. PL/M-80 3.1 emits code even for a constant false condition.
The build rejects an `edix.com` larger than 8,717 bytes.

## Keyboard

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

Saving writes a `.$$$` file first and keeps the previous version as `.BAK`
until the new file is in place. The backup is then deleted. If a stray `.$$$`
or `.BAK` file already exists, the save is refused.

EDIX preserves an unterminated final line. It refuses to save a read-only
destination and retains the SYS and user attribute bits on replacement.
Before replacing an existing file, EDIX rereads it and checks its CRC-32
against the version opened or last saved. A changed or missing file leaves
the edits in memory. This is an optimistic check using CP/M file operations,
which do not provide an atomic compare-and-replace.
