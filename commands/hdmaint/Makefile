.PHONY: all clean check
.DELETE_ON_ERROR:
all: hdmaint.com

STAGES=mbr.bin btlarge.bin ldlarge.bin
ISIS ?= isis
PLM80 = :F1:plm80
ifdef PLM80DIR
export ISIS_F4 := $(PLM80DIR)
PLM80 = :F4:plm80
endif

%.h86: %.a86 Makefile
	cpm86_asm86 $*
	test -s $@

%.bin: %.h86 bootchk.py
	python3 bootchk.py normalize $< $*.flat.h86
	h862bin $*.flat.h86 $@

# Link the native boot images as read-only data in the COM code segment.
hdboot.asm: $(STAGES) bootchk.py
	python3 bootchk.py pack $@ $(STAGES)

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

check: all
	python3 bootchk.py check hdmaint.com $(STAGES)

clean:
	$(RM) hdmaint.com *.obj *.lst *.mod *.abs *.hex *.h86 *.bin *.sym hdboot.asm
