TOOLS=ddt.com
ZXCC=zxcc
MAC=$(ZXCC) ../../dev/mac.com
RMAC=$(ZXCC) ../../dev/rmac.com
LINK80=$(ZXCC) ../../dev/link.com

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

%.rel: %.asm Makefile
	$(RM) $@
	$(RMAC) $*
	test -s $@

ddt.spr: ddt1asm.rel ddt2mon.rel
	$(RM) $@
	$(LINK80) 'ddt.spr=ddt1asm,ddt2mon[OS]'
	test -s $@

ddt.com: ddt.spr ddt0mov.hex $(HEXPAT)
	$(HEXPAT) $< $@ < ddt0mov.hex

check: all
# SHA-256 of ddt.com in cpm22bin_unix.zip
	@echo "e826b7873b0cdbb9638eab78dc39562512155fd601ac0799e6087d7af105c980  $(TOOLS)" | shasum -a 256 -c -

clean:
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref *.rel *.spr
