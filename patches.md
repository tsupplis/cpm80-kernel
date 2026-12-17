# CP/M 2.2 patch notes

The BDOS, ASM80, SUBMIT and PIP builds apply Digital Research bulletins 01–06. The bulletins are in [doc/](doc/).

Addresses below use DDT's COM load origin of 0100h. Subtract 0100h for offsets into the reference COM files.

| Note | Evidence in selected material | Decision |
| --- | --- | --- |
| 01, MOVCPM / embedded BDOS | MOVCPM at 1CD2h has the original five bytes, 0D 0D C2 DF 12. In BDOS this is the pair of decrements and branch to noupdate after wrbuff. An overwrite can leave a dirty final block under the documented deblocking policy. | Applied at diskwr2 in kernel/bdos.asm. The frozen BDOS still has its own byte comparison. |
| 02, ASM | At 1DADh ASM calls 1352h. The spare bytes at 1B8Dh are zero. | Applied in as6main.asm. Under TNYLPO the original reports a phase error on Y EQU X after X SET 1. The maintained assembler emits the correct value 01h. |
| 03, SUBMIT | At 05BBh the $$$.SUB FCB drive is zero. SUBMIT.PLM initializes dfcb to drive 0 (current drive). | Applied in submit.plm. On stock 2.2 the generated FCB selects A. The PC kernel supplies the batch drive to SUBMIT and XSUB through BDOS function 41 (A = zero-based drive). The CCP uses private function 42 to reset and log in the queue drive on warm boot. Public function 13 retains its original behaviour. |
| 04, PIP | At 1168h the original code starts with LDA 1F62h and STA 1DF7h. | Applied by pipfix.asm after checking the exact unpatched PL/M binary. |
| 05, PIP | At 0713h, 1099h and 1640h the references to 1F5Eh and 1E04h have the pre-patch ordering. | Applied at all three sites by pipfix.asm. A binary copy with the O option preserved embedded 1Ah and the following bytes under TNYLPO. |
| 06, PIP | At 0C69h MVI M,80h overwrites IOBYTE when selecting PRN. | Applied by pipfix.asm. The published replacement removes the IOBYTE store on the PRN path. |
| 09, DEBLOCK | READ clears unacnt. HOME tests hstwrt before clearing hstact. | This bulletin applies to the example deblocking driver. The V20 BIOS implements its own sector cache with synchronous writes. |

The maintained PIP checks for an occupied work name before creating it.
A failed or cancelled RDR transfer uses the same cleanup as a disk error.
PIP reports errors through private BDOS function 43. The CCP cancels the
active queue on warm boot, so PIP never deletes a destination drive's
unrelated `$$$.SUB` file.
In this PL/M-80 3.1 build, patch 04 is at 11D8h, patch 05 at 0742h,
1109h and 16B0h, and patch 06 at 0CB9h. Recheck both the instructions
and their data addresses in the unpatched binary when changing PIP.

The ED build applies the fixed-address `ed20pat.asm` move routine to the PL/M-80 3.1 output.

## Changes needed to assemble the selected sources

* SYSGEN.ASM omitted the ENDIF after its optional sector-translation table padding. MAC reported a balance error at END. The maintained file closes that conditional at the end of the table. The `org/` copy preserves the input. Code bytes agree with SYSGEN1.COM. GDISK and PDISK are single-byte DS fields filled at runtime and the reference COM has record padding.
* The `mcd80.asm` (LOAD, STAT, SUBMIT) and `mcd80p.asm` (ED, PIP) bindings declared a public `reset` symbol with no definition. ASM80 reported an undefined symbol on that declaration while still writing an object. The mcd80 binding also declared an undefined mon2a. The three commands using it have no reference to that symbol. The working copies omit the undefined exports. The command checks require a clean assembly.
