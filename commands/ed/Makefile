TOOLS=ed.com
ZXCC=zxcc
MAC=$(ZXCC) ../../dev/mac.com

.PHONY: all check clean
.DELETE_ON_ERROR:
all: $(TOOLS)

HEXCOM=../../tools/hexcom
HEXPAT=../../tools/hexpat

$(HEXCOM) $(HEXPAT):
	$(MAKE) -C ../../tools $(@F)

# Thames assigns compiler, assembler and system utilities to F1, F2 and F3.
ISISROOT ?= $(abspath $(dir $(shell command -v isis))/../share/isis)
PLM80DIR ?= $(HOME)/Projects/Emulation/intel80tools/itools/plm80/3.1
THAMES ?= $(ISISROOT)/thames
ISIS=env ISIS_F0="$(CURDIR)" ISIS_F1="$(PLM80DIR)" ISIS_F2="$(ISISROOT)/asm" ISIS_F3="$(ISISROOT)/utils" "$(THAMES)"

%.obj: %.plm Makefile $(PLM80DIR)/plm80
	$(RM) $@
	$(ISIS) :F1:plm80 $< optimize debug 'workfiles(:F0:,:F0:)'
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

ed.com: ed.hex ed20pat.hex $(HEXCOM) $(HEXPAT)
	$(HEXCOM) ed.bin < ed.hex
	$(HEXPAT) ed.bin $@ < ed20pat.hex

check: all
# SHA-256 of ed.com in cpm22bin_unix.zip
	@echo "74b91533cf72c7d6bd49d43278ffb318ae834afda93ebb75d31f3fe3b0e1aa27  $(TOOLS)" | shasum -a 256 -c -

clean:
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref *.obj *.abs *.mod *.lst ed.bin
