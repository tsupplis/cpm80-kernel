# EDIX

EDIX is a small full-screen text editor for CP/M-86, ported from the CP/M-80
PL/M-80 original. It targets the 80-column VT52 console: 23 text rows plus a
status line showing the file name, a `*` when there are unsaved edits, and the
last message.

Usage: `EDIX filename` (a single unambiguous name; `.BAK` and `.$$$` names
are refused). A missing file starts an empty buffer. Build with `make`.

## Keyboard

Keys are read raw through BDOS function 6, so control keys reach the editor
and nothing is echoed by the system.

### Movement

| Key | Action |
| --- | --- |
| Left / Right | One character left or right. |
| Up / Down | One display row up or down, keeping the column where possible. |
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
| Backspace (Ctrl-H) or Delete (7Fh) | Delete the character before the cursor. |

Both Backspace and Delete delete backwards; there is no forward delete. Other
control keys, and Insert (`ESC L`), are ignored. Characters that cannot be
displayed (control codes, 7Fh and above) are drawn as `?`.

### Selection and clipboard

| Key | Action |
| --- | --- |
| Ctrl-B | Start selecting at the cursor; press again to cancel. |
| Ctrl-C | Copy the selection to the clipboard. |
| Ctrl-X | Cut the selection to the clipboard. |
| Ctrl-V | Paste the clipboard at the cursor. |

While a selection is active the movement keys extend it, and the selected
text is shown in reverse video. Typing, Enter, Tab, Backspace/Delete and Ctrl-V
replace or delete the selection. Copy, cut and any replacement end the
selection. The clipboard is held in the same memory as the text, so the text
and clipboard together must fit in the free space; a full buffer reports
`Buffer full` or `Clipboard needs more memory`.

### Search

| Key | Action |
| --- | --- |
| Ctrl-F | Prompt for a search string on the status line and search forward. |
| Ctrl-N | Repeat the search forward. |
| Ctrl-P | Repeat the search backward. |

In the `Find` prompt, Enter accepts the string (an empty string reuses the
previous one), Backspace edits, and Ctrl-G or Ctrl-Q cancels. Matching ignores
case by default; Ctrl-S inside the prompt switches to exact case and back, and
the prompt shows which mode is active. Searches wrap around the ends of the
file and say `Wrapped`. A match becomes the selection, so typing replaces it.
Cursor keys in the prompt are ignored, and a bare Esc is not a cancel key.

### File and exit

| Key | Action |
| --- | --- |
| Ctrl-S | Save. Does nothing if an existing file is unchanged; a new file is created even when empty. |
| Ctrl-Q | Quit. With unsaved edits, press Ctrl-Q a second time to discard them. |

Saving writes a `.$$$` file first and keeps the previous version as `.BAK`
until the new file is in place; the backup is then deleted. If a stray `.$$$`
or `.BAK` file already exists, the save is refused.

EDIX preserves an unterminated final line. It refuses to save a read-only
destination and retains the SYS and user attribute bits on replacement.
Before replacing an existing file, EDIX rereads it and checks its CRC-32
against the version opened or last saved. A changed or missing file leaves
the edits in memory. This is an optimistic check using CP/M file operations,
which do not provide an atomic compare-and-replace.
