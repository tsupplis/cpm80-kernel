# CP/M 2.2 patch notes

The BDOS, ASM80, SUBMIT and PIP builds apply Digital Research bulletins 01–06. The bulletins are in [doc/](doc/).

Addresses below use DDT's COM load origin of 0100h. Subtract 0100h for offsets into the reference COM files.

| Note | Evidence in selected material | Decision |
| --- | --- | --- |
| 01, MOVCPM / embedded BDOS | MOVCPM at 1CD2h has the original five bytes, 0D 0D C2 DF 12. In BDOS this is the pair of decrements and branch to noupdate after wrbuff. An overwrite can leave a dirty final block under the documented deblocking policy. | Applied at diskwr2 in kernel/bdos.asm. The frozen BDOS still has its own byte comparison. |
| 02, ASM | At 1DADh ASM calls 1352h. The spare bytes at 1B8Dh are zero. | Applied in as6main.asm. Under TNYLPO the original reports a phase error on Y EQU X after X SET 1. The maintained assembler emits the correct value 01h. |
| 03, SUBMIT | At 05BBh the $$$.SUB FCB drive is zero. SUBMIT.PLM initializes dfcb to drive 0 (current drive). | Applied in submit.plm. On stock 2.2 the generated FCB selects A. The PC kernel supplies the batch drive to SUBMIT and XSUB through BDOS function 41 (A = zero-based drive). The CCP uses private function 42 to reset and log in the queue drive on warm boot. Public function 13 retains its original behaviour. |
| 04, PIP | An equal-length quit string can match prematurely after the start string. | `GETSOURCE` resets `MATCHLEN` after saving the start text length. |
| 05, PIP | A file-to-file object transfer with character processing can stop at an embedded Ctrl-Z. | `GETSOURCEC` and `READ$EOF` use the object-transfer flag. The general copy path also sets it for COM input. |
| 06, PIP | PRN used to force the list device to LPT. | PRN formats the text and follows the current list assignment without selecting LPT. |
| 09, DEBLOCK | READ clears unacnt. HOME tests hstwrt before clearing hstact. | This bulletin applies to the example deblocking driver. The V20 BIOS implements its own sector cache with synchronous writes. |

PIP reuses the work file unless its drive, user and name match an input.
A failed or cancelled RDR transfer uses the same cleanup as a disk error.
PIP reports errors through private BDOS function 43. The CCP cancels the
active queue on warm boot, so PIP never deletes a destination drive's
unrelated `$$$.SUB` file.

PIP implements bulletins 04–06 directly in [pip.plm](commands/pip/pip.plm).
ED links the optimized 8080 text movement routine in [edmove.asm](commands/ed/edmove.asm).
[ed.plm](commands/ed/ed.plm) passes the buffer base to MOVGAP. The linker resolves the cursor and line-counter symbols.
Both builds convert the linked Intel HEX output directly to COM.

## Changes needed to assemble the selected sources

* SYSGEN.ASM omitted the ENDIF after its optional sector-translation table padding. MAC reported a balance error at END. The maintained file closes that conditional at the end of the table. The `org/` copy preserves the input. Code bytes agree with SYSGEN1.COM. GDISK and PDISK are single-byte DS fields filled at runtime and the reference COM has record padding.
* The `mcd80.asm` (LOAD, STAT, SUBMIT) and `mcd80p.asm` (ED, PIP) bindings declared a public `reset` symbol with no definition. ASM80 reported an undefined symbol on that declaration while still writing an object. The mcd80 binding also declared an undefined mon2a. The three commands using it have no reference to that symbol. The working copies omit the undefined exports. The command checks require a clean assembly.
