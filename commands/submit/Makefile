TNYLPO ?= tnylpo
TOOLS=submit.com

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

submit.mod: submit.obj mcd80.obj
	$(RM) $@
	$(ISIS) :F3:link 'submit.obj,mcd80.obj,:F3:plm80.lib' to $@
	test -s $@

%.abs: %.mod Makefile
	$(RM) $@
	$(ISIS) :F3:locate $< to $@ 'code(0100h)'
	test -s $@

%.hex: %.abs Makefile
	$(RM) $@
	$(ISIS) :F3:objhex $< to $@
	test -s $@

%.com: %.hex
	HEXCOM_NO_PAD=1 $(HEXCOM) $*

test: all
	@set -e; mkdir -p tests/work; trap '$(RM) -r "$(CURDIR)/tests/work"' EXIT; \
	cd tests/work; \
	printf 'type file\r\n\032' > batch.sub; \
	$(TNYLPO) -b ../../submit.com batch; \
	test "$$(wc -c < '$$$$$$.sub')" -eq 128; \
	printf '\011TYPE FILE\000' > expected; \
	dd if='$$$$$$.sub' bs=11 count=1 2>/dev/null | cmp expected -

clean:
	$(RM) -r tests/work
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref *.obj *.abs *.mod *.lst
