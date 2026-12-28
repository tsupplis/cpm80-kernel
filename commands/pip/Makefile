TNYLPO ?= tnylpo
TOOLS=pip.com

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

pip.mod: pip.obj mcd80p.obj
	$(RM) $@
	$(ISIS) :F3:link 'pip.obj,mcd80p.obj,:F3:plm80.lib' to $@
	test -s $@

%.abs: %.mod Makefile
	$(RM) $@
	$(ISIS) :F3:locate $< to $@ 'code(0100h)'
	test -s $@

%.hex: %.abs Makefile
	$(RM) $@
	$(ISIS) :F3:objhex $< to $@
	test -s $@

pip.com: pip.hex
	HEXCOM_NO_PAD=1 $(HEXCOM) pip

test: all
	@set -e; mkdir -p tests/work; trap '$(RM) -r "$(CURDIR)/tests/work"' EXIT; \
	cd tests/work; \
	printf 'BEFORE ONE 222 TWO AFTER\r\n\032' > text.txt; \
	$(TNYLPO) -b ../../pip.com "$$(printf 'part.txt=text.txt[sONE\032qTWO\032]')"; \
	printf 'ONE 222 TWO\r\n' | dd bs=128 conv=sync 2>/dev/null | tr '\000' '\032' > expected; \
	cmp expected part.txt; \
	printf 'abc\032xyz' | dd bs=128 conv=sync 2>/dev/null | tr '\000' . > obj.dat; \
	$(TNYLPO) -b ../../pip.com 'copy.dat=obj.dat[ou]'; \
	printf 'ABC\032XYZ' | dd bs=128 conv=sync 2>/dev/null | tr '\000' . > expected; \
	cmp expected copy.dat

clean:
	$(RM) -r tests/work
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref *.obj *.abs *.mod *.lst
