TOOLS=edix.com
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

edix.mod: edix.obj cpmio.obj
	$(RM) $@
	$(ISIS) :F3:link 'cpmio.obj,edix.obj,:F3:plm80.lib' to $@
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
	$(RM) edix.com *.obj *.lst *.mod *.abs *.hex

KERNEL ?= ../../kernel/tests/work
test: all $(KERNEL)/os.img $(KERNEL)/pce.cfg tests/test_edix.py tests/test_display.py ../../tests/test_cpmboot.py
	@set -e; mkdir -p tests/work; trap '$(RM) -r tests/work' EXIT; \
	export TMPDIR="$(CURDIR)/tests/work" PYTHONOPTIMIZE=0; \
	python3 -B tests/test_display.py; \
	python3 -B tests/test_edix.py "$(KERNEL)/os.img"
