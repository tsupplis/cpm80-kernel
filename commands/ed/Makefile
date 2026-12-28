TNYLPO ?= tnylpo
TOOLS=ed.com

.PHONY: all test clean
.DELETE_ON_ERROR:
all: $(TOOLS)

HEXCOM=pcdev_hexcom

ISIS ?= isis
PLM80 = :F1:plm80
ifdef PLM80DIR
export ISIS_F4 := $(PLM80DIR)
PLM80 = :F4:plm80
endif

%.obj: %.plm Makefile
	$(RM) $@
	$(ISIS) $(PLM80) $< optimize debug 'workfiles(:F0:,:F0:)'
	test -s $@
	grep -Eiq 'PL/M-?80.*V3\.1' $*.lst
	grep -Eiq '^[[:space:]]*0 PROGRAM ERROR' $*.lst

%.obj: %.asm Makefile
	$(RM) $@
	$(ISIS) :F2:asm80 $<
	test -s $@
	grep -Eiq 'ASSEMBLY COMPLETE,[[:space:]]*0 ERROR|ASSEMBLY COMPLETE,[[:space:]]*NO ERROR' $*.lst

ed.mod: ed.obj edmove.obj mcd80p.obj
	$(RM) $@
	$(ISIS) :F3:link 'mcd80p.obj,ed.obj,edmove.obj,:F3:plm80.lib' to $@ > edlink.lst 2>&1
	cat edlink.lst
	! grep -qi 'UNRESOLVED EXTERNAL' edlink.lst
	test -s $@

%.abs: %.mod Makefile
	$(RM) $@
	$(ISIS) :F3:locate $< to $@ 'code(0100h)' 'stacksize(80)'
	test -s $@

%.hex: %.abs Makefile
	$(RM) $@
	$(ISIS) :F3:objhex $< to $@
	test -s $@

ed.com: ed.hex
	HEXCOM_NO_PAD=1 $(HEXCOM) ed

test: all
	@set -e; mkdir -p tests/work; trap '$(RM) -r "$(CURDIR)/tests/work"' EXIT; \
	cd tests/work; \
	printf 'ONE\r\nTWO\r\nTHREE\r\nFOUR\r\n' | dd bs=128 conv=sync 2>/dev/null | tr '\000' '\032' > original; \
	cp original edit.txt; \
	printf '#A\nB\n2L\n-K\nK\nB\n-B\nB\nE\n' | $(TNYLPO) -b ../../ed.com edit.txt; \
	printf 'ONE\r\nFOUR\r\n' | dd bs=128 conv=sync 2>/dev/null | tr '\000' '\032' > expected; \
	cmp expected edit.txt; \
	cmp original edit.bak

clean:
	$(RM) -r tests/work
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref *.obj *.abs *.mod *.lst
