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

# PL/M-80 3.1 compiles both branches of a constant IF. Strip only the
# 86-specific blocks and retain source line numbers for diagnostics.
.INTERMEDIATE: ed80.plm edix.hex
ed80.plm: edix.plm Makefile
	awk '$$0 == "/* IF CPM86 */" { if (skip) exit 1; skip = 1 } \
	     $$0 == "/* ENDIF */" { if (!skip) exit 1; skip = 0; print ""; next } \
	     { print (skip ? "" : $$0) } END { if (skip) exit 1 }' $< > $@ || \
	     { echo "$<: unbalanced CPM86 markers" >&2; exit 1; }

edix.obj: ed80.plm Makefile
	$(RM) $@
	$(ISIS) $(PLM80) $< optimize debug 'object($@)' 'print(edix.lst)' 'workfiles(:F0:,:F0:)'
	test -s $@
	grep -Eiq 'PL/M-?80.*V3\.1' edix.lst
	grep -Eiq '^[[:space:]]*0 PROGRAM ERROR' edix.lst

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

edix.com: edix.hex
	HEXCOM_NO_PAD=1 $(HEXCOM) edix
	test -s $@
	@test "$$(wc -c < $@)" -le 8717 || { echo "$@ exceeds 8717 bytes" >&2; exit 1; }

clean:
	$(RM) -r tests/work
	$(RM) edix.com ed80.plm *.obj *.lst *.mod *.abs *.hex

KERNEL ?= ../../kernel/tests/work
test: all $(KERNEL)/os.img $(KERNEL)/pce.cfg tests/test_edix.py tests/test_display.py ../../tests/test_cpmboot.py
	@set -e; mkdir -p tests/work; trap '$(RM) -r tests/work' EXIT; \
	export TMPDIR="$(CURDIR)/tests/work" PYTHONOPTIMIZE=0; \
	python3 -B tests/test_display.py; \
	python3 -B tests/test_edix.py "$(KERNEL)/os.img"
