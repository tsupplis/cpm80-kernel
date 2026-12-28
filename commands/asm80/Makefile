TOOLS=asm80.com
TNYLPO=tnylpo
MAC=$(TNYLPO) -n ../../dev/mac80.com

.PHONY: all test clean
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

test: all
	@set -e; mkdir -p tests/work; trap '$(RM) -r "$(CURDIR)/tests/work"' EXIT; \
	cd tests/work; \
	printf '\torg 100h\r\n\tmvi a,42h\r\n\tret\r\n\tend\r\n\032' > tiny.asm; \
	$(TNYLPO) -b ../../asm80.com tiny; \
	grep -F ':030100003E42C9B3' tiny.hex

clean:
	$(RM) -r tests/work
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref $(addsuffix .bin,$(MODULES))
