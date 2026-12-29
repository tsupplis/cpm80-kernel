EDIX and EDCONF for CP/M-80
==========================

EDIX.COM starts with the IBM PC CP/M-86 VT52 profile. The screen has
80 columns, 23 text rows and one status row. Run EDIX NOTES.TXT to edit
a file. Ctrl-L displays Help, Ctrl-S saves and Ctrl-Q quits. Press Quit
twice to discard unsaved changes. Ctrl-B marks, Ctrl-C copies, Ctrl-X
cuts and Ctrl-V pastes. Ctrl-F finds and Ctrl-N repeats the search.

EDCONF EDIX.COM              List the installed terminal and keys.
EDCONF EDIX.COM /L           List without pausing.
EDCONF EDIX.COM VT100.CFG    Install a complete profile in EDIX.COM.
EDCONF EDIX.COM IBMPC.CFG    Restore the IBM PC configuration.

Press Space for the next page or Esc to stop. Use the EDIX.COM and
EDCONF.COM from the same kit. EDCONF checks the EDIX-T02 signature and
applies the CFG to EDIX.COM in place. It creates no other file.
An interrupted write may leave a partial profile. If that happens,
copy EDIX.COM from the kit and apply the profile again. EDIX reads its
own installed table, so you can take the CFG files off the disk.

Choose a profile that matches the actual console. Only bytes delivered
by BDOS direct console input can be used. Disable XON/XOFF or rebind
Ctrl-S and Ctrl-Q if your connection intercepts them.

IBMPC   IBM PC CP/M-86 VT52. End is Ctrl-Z, Page Down is Ctrl-J.
VT52    DEC VT52. Uses alternate keypad mode.
VT100   DEC VT100 in ANSI mode. Both cursor modes are accepted.
ANSI    ANSI/xterm with cursor visibility, editing keys and keypad.
H19     Heath H19 in Heath mode. Its cursor controls differ from IBM.
ADM3A   Lear Siegler ADM-3A with cursor addressing enabled.
TVI925  TeleVideo 925. F1, F2 and F3 give Help, Save and Quit.
KAYPRO  Kaypro II with the original 80-column console.

On VT52, VT100, ANSI and H19 the alternate keypad has these bindings.

     7 Home     8 Up      9 Page Up
     4 Left     5 Ignore  6 Right
     1 End      2 Down    3 Page Down
     0 Insert   . Delete  Enter

Insert is ignored because typing always inserts. The first three
function codes in the profile give Help, Save and Quit. On ADM3A,
TVI925 and KAYPRO use Ctrl-K/J/H/L for up/down/left/right, Ctrl-O for
Help, Ctrl-^ for Home, Ctrl-] for End, Ctrl-R/E for Page Up/Down,
Ctrl-G for Delete and DEL for Backspace. Terminals without reverse
video still support selection. The status line shows the commands.

Making a profile
----------------

Copy a CFG file to another 8.3 name. Keep all headings and fields.
Use ASCII with CR LF and a final Ctrl-Z (1Ah), or Unix LF. Lines
may contain up to 100 characters. A semicolon starts a comment line.

NAME is 1 to 16 characters. WAIT is a hex byte. After a partial key,
EDIX polls for the next byte 1 + 16 * WAIT times. This depends on CPU
speed. Increase it for a slow link or decrease it for faster bare Esc.

[SCREEN] uses up to ten space-separated bytes or tokens per field.
Bytes are hex 00 through 7F. POSITION must contain one row and one
column. ROW and COL emit decimal numbers starting at one. ROW+32 and
COL+32 emit a zero-based coordinate plus 32 as a single byte. CLEAR
must clear and home. LEFTONE moves left one cell. Leave unsupported
optional codes empty. Supply both or neither for INSERTLINE/DELETELINE,
REVERSE/NORMAL and SHOWCURSOR/HIDECURSOR. INIT and RESET run at editor
entry and exit.

[KEYS] and [COMMANDS] take one to eight hex bytes per binding. Start
with a control byte or DEL. Zero cannot be read as a key. Repeat a name
for alternate bindings. All bindings together have 338 bytes including
two bytes per entry. Avoid duplicates and prefix collisions. Esc alone
can coexist with longer Esc sequences. The first binding is shown in
Help. For long key labels the opening status shows Save and Quit only.
Control keys display as Ctrl-X, escape as Esc and sequences as hex.
Use IGNORE in [KEYS] for a key that should do nothing. EDIX consumes
the entire sequence, including any printable bytes that follow Esc.
