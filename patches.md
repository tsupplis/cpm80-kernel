# CP/M 2.2 source selection and patch decisions

The first build target is the archived distribution. The maintained BDOS, ASM, SUBMIT and PIP builds include the six numbered DRI fixes. Frozen sources and base COM files retain their distribution bytes.

## Source choices

| Component | Working source and reason |
| --- | --- |
| CCP and BDOS | Use OS2CCP.ASM and OS3BDOS.ASM from cpm2-plm.zip. They reproduce both slots in MOVCPM1.COM. The Caldera OS3BDOS1.ASM loses the console input branch and label. The Unix versions introduce relocatable sections for the SPR/PRL build. |
| CBIOS and MDS examples | Use the historical CBIOS.ASM skeleton. OS4BIOS.ASM and BIOS.ASM are identical MDS-800 drivers. Keep one copy under its system module name. |
| ASM | Use the Unix AS1IO and AS2SCAN modules for the released 2.0 banner and GNCN scanner change. The remaining five historical modules supply the same assembly. Keep earlier working-tree copies of replaced modules in each command's org directory. |
| DDT and XSUB | Use Unix DDT1ASM, DDT2MON and XSUB1 for RMAC sections, layout and relocation. Keep the historical DDT0MOV and XSUB0 loaders. The Unix build supplies exact reproducible comparison COMs. |
| DUMP, SYSGEN and MOVCPM | Use the historical assembly. The Unix versions add no required implementation change. CPMOVE builds the relocator. A complete MOVCPM also needs the system payload and relocation map. |
| ED, LOAD, PIP, STAT and SUBMIT | Use the historical PL/M sources. The Unix sources have the same program text apart from notices and whitespace. Use the Unix BDOS bindings and link order. ED1.COM agrees with the Unix ED rebuild through its complete length. ED.COM is a distinct variant. |
| PC and V20 donors | Copy the PC boot sector, loader, BIOS and its two includes from the sibling CP/M-86 tree. Keep its disk-definition input beside the generated table. The sibling pc816.lib is the bridge reference and still depends on the donor's CCP and BIOS. The donor loader still expects a CP/M-86 image. |

## Applied DRI patches

The original seven numbered bulletins from cpm22pat.zip are preserved byte-for-byte in [doc/](doc/). Checks for the maintained outputs use expected bytes derived from the historical reference images and the edits printed in those bulletins.

Addresses below use DDT's COM load origin of 0100h. Subtract 0100h for offsets into the archived COM files.

| Note | Evidence in selected material | Decision |
| --- | --- | --- |
| 01, MOVCPM / embedded BDOS | MOVCPM at 1CD2h has the original five bytes, 0D 0D C2 DF 12. In BDOS this is the pair of decrements and branch to noupdate after wrbuff. An overwrite can leave a dirty final block under the documented deblocking policy. | Applied at diskwr2 in kernel/bdos.asm. The frozen BDOS still has its own byte comparison. Test overwrite, close and reread when the native BIOS is wired. |
| 02, ASM | At 1DADh ASM calls 1352h. The spare bytes at 1B8Dh are zero. The Unix scanner correction solves a separate problem. | Applied in as6main.asm. Under TNYLPO the original reports a phase error on Y EQU X after X SET 1. The maintained assembler emits the correct value 01h. |
| 03, SUBMIT | At 05BBh the $$$.SUB FCB drive is zero. SUBMIT.PLM initializes dfcb to drive 0 (current drive). | Applied in submit.plm. The generated FCB selects A for the CCP submit queue. |
| 04, PIP | At 1168h the original code starts with LDA 1F62h and STA 1DF7h. | Applied by pipfix.asm after checking the exact unpatched PL/M binary. |
| 05, PIP | At 0713h, 1099h and 1640h the references to 1F5Eh and 1E04h have the pre-patch ordering. | Applied at all three sites by pipfix.asm. A binary copy with the O option preserved embedded 1Ah and the following bytes under TNYLPO. |
| 06, PIP | At 0C69h MVI M,80h overwrites IOBYTE when selecting PRN. | Applied by pipfix.asm. The published replacement removes the IOBYTE store on the PRN path. |
| 09, DEBLOCK | READ clears unacnt. HOME tests hstwrt before clearing hstact. Both edits from the note already appear in both archived source copies. The example repeats the home label. | No second application. Check the equivalent cache transitions in the native BIOS when it is adapted. |

The archive's numbered patch directory lists 01–06 and 09. The numbered APN files are application notes. APN 10 is relevant if booting from drives other than A. APNs 12 and 13 overlap SUBMIT.001 and PIP-XSUB.PAT. These change command input conventions and are optional. SUBMIT.002, DEXSUB and SEEP describe helper commands. MAC/RMAC/LINK/ZSID patches concern optional tools. The separate CPM22.SPR member has no verified role in this build.

ED20PAT.ASM is a fixed-address mem$move overlay in the historical ED rebuild recipe. Use it with the matching PL/M 3.1 layout and compare the resulting ED.COM with the Unix reference. Patch 09 was already present in deblock.asm. The optional application notes and third-party modifications remain separate from these seven DRI bulletins.

## Changes needed to assemble the selected sources

* SYSGEN.ASM omitted the ENDIF after its optional sector-translation table padding. MAC reported a balance error at END. The maintained file closes that conditional at the end of the table. The `org/` copy preserves the input. Code bytes agree with SYSGEN1.COM. GDISK and PDISK are single-byte DS fields filled at runtime and the reference COM has record padding.
* The Unix `mcd80.asm` (LOAD, STAT, SUBMIT) and `mcd80p.asm` (ED, PIP) bindings declared a public `reset` symbol with no definition. ASM80 reported an undefined symbol on that declaration while still writing an object. The mcd80 binding also declared an undefined mon2a. The three commands using it have no reference to that symbol. The working copies omit the undefined exports. The archive retains the exact inputs. The command checks require a clean assembly and compare the linked program with the Unix binary.
