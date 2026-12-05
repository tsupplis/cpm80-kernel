TOOLS=xsub.com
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

xsub1.spr: xsub1.rel
	$(RM) $@
	$(LINK80) 'xsub1.spr=xsub1[OS]'
	test -s $@

xsub.com: xsub1.spr xsub0.hex $(HEXPAT)
	$(HEXPAT) $< $@ < xsub0.hex

check: all
# SHA-256 of xsub.com in cpm22bin_unix.zip
	@echo "24e47ace80e62adaa67598f5423349089c24e84eae93d0e13633af4f2b10ccd9  $(TOOLS)" | shasum -a 256 -c -

clean:
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref *.rel *.spr
