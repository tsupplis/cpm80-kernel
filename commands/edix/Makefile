TOOLS=edix.com edconf.com

.PHONY: all test clean
# ISIS PL/M-80 uses fixed workfile names on F0. Keep this component serial.
.NOTPARALLEL:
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
.INTERMEDIATE: ed80.plm edix.hex edconf.hex
ed80.plm: edix.plm Makefile
	awk '$$0 == "/* IF CPM86 */" { if (skip) exit 1; skip = 1 } \
	     $$0 == "/* ENDIF */" { if (!skip) exit 1; skip = 0; print ""; next } \
	     { print (skip ? "" : $$0) } END { if (skip) exit 1 }' $< > $@ || \
	     { echo "$<: unbalanced CPM86 markers" >&2; exit 1; }

edix.obj: ed80.plm edterm.def Makefile
edconf.obj: edconf.plm edterm.def Makefile
edix.obj edconf.obj:
	$(RM) $@
	$(ISIS) $(PLM80) $< optimize debug 'object($@)' 'print($(@:.obj=.lst))' 'workfiles(:F0:,:F0:)'
	test -s $@
	grep -Eiq 'PL/M-?80.*V3\.1' $(@:.obj=.lst)
	grep -Eiq '^[[:space:]]*0 PROGRAM ERROR' $(@:.obj=.lst)

entry.obj cpmio.obj: %.obj: %.asm Makefile
	$(RM) $@
	$(ISIS) :F2:asm80 $<
	test -s $@
	grep -Eiq 'ASSEMBLY COMPLETE,[[:space:]]*(0 ERROR|NO ERROR)' $*.lst

# ENTRY is just the COM jump. CPMIO must come last so its DSEG label
# follows all static data and agrees with PL/M's .memory.
$(TOOLS:.com=.mod): %.mod: entry.obj %.obj cpmio.obj Makefile
	$(RM) $@
	$(ISIS) :F3:link 'entry.obj,$*.obj,:F3:plm80.lib,cpmio.obj' to $@
	test -s $@

%.abs: %.mod Makefile
	$(RM) $@
	$(ISIS) :F3:locate $< to $@ 'code(0100h)' 'stacksize(128)'
	test -s $@

%.hex: %.abs Makefile
	$(RM) $@
	$(ISIS) :F3:objhex $< to $@
	test -s $@

$(TOOLS): %.com: %.hex Makefile
	HEXCOM_NO_PAD=1 $(HEXCOM) $*
	test -s $@

clean:
	$(RM) -r tests/work
	$(RM) $(TOOLS) ed80.plm entry.obj entry.lst cpmio.obj cpmio.lst $(TOOLS:.com=.obj) $(TOOLS:.com=.lst)
	$(RM) $(TOOLS:.com=.mod) $(TOOLS:.com=.abs) $(TOOLS:.com=.hex)

KERNEL ?= ../../kernel/tests/work
PROFILES = ibmpc vt52 vt100 ansi adm3a h19 tvi925 kaypro
test: all $(KERNEL)/os.img $(KERNEL)/pce.cfg $(addsuffix .cfg,$(PROFILES)) \
      tests/limit.asm tests/test_edix.py tests/test_display.py tests/test_profiles.py \
      tests/test_save.py tests/test_sessions.py ../../tests/test_cpmboot.py
	@set -e; mkdir -p tests/work; trap '$(RM) -r tests/work' EXIT; \
	export TMPDIR="$(CURDIR)/tests/work" PYTHONOPTIMIZE=0; \
	cp tests/limit.asm tests/work/; \
	(cd tests/work && $(ISIS) :F2:asm80 limit.asm && \
	    grep -Eiq 'ASSEMBLY COMPLETE,[[:space:]]*(0 ERROR|NO ERROR)' limit.lst && \
	    $(ISIS) :F3:objhex limit.obj to limit.hex && $(HEXCOM) limit); \
	python3 -B tests/test_profiles.py memory; \
	python3 -B tests/test_display.py; \
	python3 -B tests/test_profiles.py invalid; \
	for profile in $(PROFILES); do \
		python3 -B tests/test_profiles.py "$$profile"; \
	done; \
	python3 -B tests/test_display.py tests/work/ibmpc.com; \
	python3 -B tests/test_save.py; \
	for seed in 0 100 200 300; do \
		python3 -B tests/test_sessions.py $$seed 100 & jobs="$$jobs $$!"; \
	done; \
	for job in $$jobs; do wait $$job; done; \
	python3 -B tests/test_edix.py "$(KERNEL)/os.img"; \
	python3 -B tests/test_edix.py "$(KERNEL)/os.img" --restore; \
	for profile in $(PROFILES); do \
		echo "Testing $$profile in PCE"; \
		python3 -B tests/test_edix.py "$(KERNEL)/os.img" --profile "$$profile"; \
	done
