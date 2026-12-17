TOOLS=asm80.com
TNYLPO=tnylpo
MAC=$(TNYLPO) -n ../../dev/mac80.com

.PHONY: all check clean
.DELETE_ON_ERROR:
all: $(TOOLS)

HEXCOM=pcdev_hexcom
HEXPAT=pcdev_hexpat

%.hex: %.asm Makefile
	$(RM) $@
	$(MAC) $*
	test -s $@

MODULES=as0com as1io as2scan as3sym as4sear as5oper as6main
asm80.com: $(addsuffix .hex,$(MODULES))
	HEXCOM_NO_PAD=1 $(HEXCOM) as0com
	mv as0com.com as0com.bin
	@set -e; prev=as0com; for mod in $(filter-out as0com,$(MODULES)); do \
	  $(HEXPAT) $$prev.bin $$mod.bin < $$mod.hex; prev=$$mod; done
	cp as6main.bin $@

check: all

clean:
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref $(addsuffix .bin,$(MODULES))
