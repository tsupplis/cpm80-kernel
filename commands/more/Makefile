TOOLS=more.com
TNYLPO=tnylpo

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

cpmio.obj: cpmio.asm Makefile
	$(RM) $@
	$(ISIS) :F2:asm80 $<
	test -s $@
	grep -Eiq 'ASSEMBLY COMPLETE,[[:space:]]*(0 ERROR|NO ERROR)' cpmio.lst

more.mod: more.obj cpmio.obj
	$(RM) $@
	$(ISIS) :F3:link 'more.obj,cpmio.obj,:F3:plm80.lib' to $@
	test -s $@

%.abs: %.mod Makefile
	$(RM) $@
	$(ISIS) :F3:locate $< to $@ 'code(0100h)' 'stacksize(128)'
	test -s $@

%.hex: %.abs Makefile
	$(RM) $@
	$(ISIS) :F3:objhex $< to $@
	test -s $@

%.com: %.hex
	HEXCOM_NO_PAD=1 $(HEXCOM) $*

clean:
	$(RM) -r tests/work
	$(RM) more.com *.obj *.lst *.mod *.abs *.hex

test: all
	@set -e; mkdir -p tests/work; trap '$(RM) -r "$(CURDIR)/tests/work"' EXIT; \
	cd tests/work; \
	i=1; while test $$i -le 30; do echo "line $$i"; i=$$((i+1)); done > more.txt; \
	{ printf '%160s\n' ' ' | tr ' ' x; sed '1d' more.txt; } > wrap.txt; \
	printf x | $(TNYLPO) -b ../../more.com more.txt > output; \
	grep -Fx 'line 30' output; grep -F '[more]' output; \
	for key in q Q '\003'; do \
		printf "$$key" | $(TNYLPO) -b ../../more.com more.txt > output; \
		grep -Fx 'line 23' output; if grep -Fx 'line 24' output; then exit 1; fi; \
	done; \
	printf q | $(TNYLPO) -b ../../more.com wrap.txt > output; \
	grep -Fx 'line 21' output; if grep -Fx 'line 22' output; then exit 1; fi; \
	$(TNYLPO) -b ../../more.com missing.txt | grep -Fx 'File not found'
