TOOLS=asm.com
ZXCC=zxcc
MAC=$(ZXCC) ../../dev/mac.com

.PHONY: all check clean
.DELETE_ON_ERROR:
all: $(TOOLS)

HEXCOM=../../tools/hexcom
HEXPAT=../../tools/hexpat

$(HEXCOM) $(HEXPAT):
	$(MAKE) -C ../../tools $(@F)

%.hex: %.asm Makefile
	$(RM) $@
	$(MAC) $*
	test -s $@

MODULES=as0com as1io as2scan as3sym as4sear as5oper as6main
asm.com: $(addsuffix .hex,$(MODULES)) $(HEXCOM) $(HEXPAT)
	$(HEXCOM) as0com.bin < as0com.hex
	@set -e; prev=as0com; for mod in $(filter-out as0com,$(MODULES)); do \
	  $(HEXPAT) $$prev.bin $$mod.bin < $$mod.hex; prev=$$mod; done
	cp as6main.bin $@

check: all
# SHA-256 of asm.com in cpm22bin_unix.zip
	@echo "f71ce5d513bcca0726fbfa1b50f8bd43ec8832e3179e4dccfa56950576258e07  $(TOOLS)" | shasum -a 256 -c -

clean:
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref $(addsuffix .bin,$(MODULES))
