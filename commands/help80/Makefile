TOOLS=help80.com help80.hlp
# Topics of the OS disk commands, then of the built-in and development tools.
TOPICS=asm80 cls ddt80 dump ed edix go80 go86 help80 hexcom load pip stat submit xsub dform hdmaint ver80 runz80 more \
	dir era ren save type user mac80 rmac80 link80 lib80 sid80
TNYLPO=tnylpo

.PHONY: all check clean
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

help80.mod: help80.obj mcd80.obj
	$(RM) $@
	$(ISIS) :F3:link 'help80.obj,mcd80.obj,:F3:plm80.lib' to $@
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

# Native HELP80 creates a random-access topic index from the CP/M text records.
help80.hlp: help80.com help.dat
	$(RM) $@
	$(TNYLPO) -n help80.com '[C]'
	test -s $@

check: all
	printf '\n' | $(TNYLPO) -n help80.com user | grep -F 'The USER command sets the current user number.'
	python3 test/help80.py $(TOPICS)

clean:
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref *.obj *.abs *.mod *.lst
