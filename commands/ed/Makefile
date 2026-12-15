TOOLS=ed.com
TNYLPO=tnylpo
MAC=$(TNYLPO) -n ../../dev/mac80.com

.PHONY: all check clean
.DELETE_ON_ERROR:
all: $(TOOLS)

HEXCOM=pcdev_hexcom
HEXPAT=pcdev_hexpat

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

ed.mod: ed.obj mcd80p.obj
	$(RM) $@
	$(ISIS) :F3:link 'mcd80p.obj,ed.obj,:F3:plm80.lib' to $@
	test -s $@

%.abs: %.mod Makefile
	$(RM) $@
	$(ISIS) :F3:locate $< to $@ 'code(0100h)' 'stacksize(80)'
	test -s $@

%.hex: %.abs Makefile
	$(RM) $@
	$(ISIS) :F3:objhex $< to $@
	test -s $@

%.hex: %.asm Makefile
	$(RM) $@
	$(MAC) $*
	test -s $@

ed.com: ed.hex ed20pat.hex
	HEXCOM_NO_PAD=1 $(HEXCOM) ed
	mv ed.com ed.bin
	@echo "c06701728c173fbef7c4e657342abf905b96e7f58d5db0357ac85228576f6991  ed.bin" | shasum -a 256 -c -
	$(HEXPAT) ed.bin $@ < ed20pat.hex

check: all
# ED with reserved-name and wildcard checks.
	@echo "8a9888fddb5510dd83e67cc1e20f34f310a8d7524ca7a4739bac4966136b2721  $(TOOLS)" | shasum -a 256 -c -

clean:
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref *.obj *.abs *.mod *.lst ed.bin
