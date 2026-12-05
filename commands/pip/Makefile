TOOLS=pip.com

.PHONY: all check clean
.DELETE_ON_ERROR:
all: $(TOOLS)

HEXCOM=../../tools/hexcom

$(HEXCOM):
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

%.com: %.hex $(HEXCOM)
	$(HEXCOM) $@ < $<

check: all
# SHA-256 of pip.com in cpm22bin_unix.zip
	@echo "7bb0ed1d9aed5bf6ff41dfbb74b909feae49d66bedc7445ab48365fbdda87b38  $(TOOLS)" | shasum -a 256 -c -

clean:
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref *.obj *.abs *.mod *.lst
