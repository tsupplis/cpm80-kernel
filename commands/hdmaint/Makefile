.PHONY: all test clean
.DELETE_ON_ERROR:
all: hdmaint.com

STAGES=mbr.bin bootsect.bin loader.bin
H862BIN=pcdev_h862bin
BIN2ASM=pcdev_bin2asm
ISIS ?= isis
PLM80 = :F1:plm80
ifdef PLM80DIR
export ISIS_F4 := $(PLM80DIR)
PLM80 = :F4:plm80
endif

%.h86: %.a86 Makefile
	cpm86_asm86 $*
	test -s $@

# Each absolute JMPF target adds one 17-byte H86 declaration (CRLF).
# Check the exact records before passing the remaining image to H862BIN.
mbr.hex: mbr.h86 Makefile
	printf ':02000085006019\r\n:02000085000079\r\n' > $@
	dd if=$< bs=17 count=2 | cmp - $@
	dd if=$< of=$@ bs=17 skip=2

bootsect.hex: bootsect.h86 Makefile
	printf ':0200008507C0B2\r\n:02000085302029\r\n' > $@
	dd if=$< bs=17 count=2 | cmp - $@
	dd if=$< of=$@ bs=17 skip=2

mbr.bin: mbr.hex
bootsect.bin: bootsect.hex
loader.bin: loader.h86
$(STAGES):
	$(H862BIN) $< $@

# Publish the three checked stages as one ASM80 code-segment symbol.
hdboot.bin: $(STAGES) Makefile
	test "$$(wc -c < mbr.bin)" -eq 512
	test "$$(wc -c < bootsect.bin)" -eq 512
	test "$$(wc -c < loader.bin)" -eq 6144
	test "$$(od -A n -j 510 -t x1 mbr.bin | tr -d ' ')" = 55aa
	test "$$(od -A n -j 510 -t x1 bootsect.bin | tr -d ' ')" = 55aa
	cat $(STAGES) > $@

hdboot.asm: hdboot.bin Makefile
	printf ' name hdboot\n public stages\n cseg\nstages:\n' > $@
	$(BIN2ASM) -m $< >> $@
	printf ' end\n' >> $@
	unix2dos $@

%.obj: %.asm Makefile
	$(RM) $@
	$(ISIS) :F2:asm80 $<
	test -s $@
	grep -Eiq 'ASSEMBLY COMPLETE,[[:space:]]*(0 ERROR|NO ERROR)' $*.lst

%.obj: %.plm Makefile
	$(RM) $@
	$(ISIS) $(PLM80) $< optimize debug 'workfiles(:F0:,:F0:)'
	test -s $@
	grep -Eiq 'PL/M-?80.*V3\.1' $*.lst
	grep -Eiq '^[[:space:]]*0 PROGRAM ERROR' $*.lst

hdmain.mod: hdmain.obj part.obj volume.obj hdio.obj hdboot.obj
	$(RM) $@
	$(ISIS) :F3:link 'hdmain.obj,part.obj,volume.obj,hdio.obj,hdboot.obj,:F3:plm80.lib' to $@
	test -s $@

hdmain.abs: hdmain.mod Makefile
	$(RM) $@
	$(ISIS) :F3:locate $< to $@ 'code(0100h)' 'stacksize(512)'
	test -s $@

hdmain.hex: hdmain.abs
	$(RM) $@
	$(ISIS) :F3:objhex $< to $@
	test -s $@

hdmaint.com: hdmain.hex
	HEXCOM_NO_PAD=1 pcdev_hexcom hdmain
	mv hdmain.com $@

test: all
	@set -e; trap '$(MAKE) -C tests clean || exit 1' EXIT; \
	$(MAKE) -C tests all; $(MAKE) -C tests test

clean:
	$(RM) -r tests/work
	$(RM) hdmaint.com *.obj *.lst *.mod *.abs *.hex *.h86 *.bin *.sym hdboot.asm
