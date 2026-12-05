TOOLS=sysgen.com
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

%.com: %.hex $(HEXCOM)
	$(HEXCOM) $@ < $<

# Only the emitted addresses are comparable. The original includes
# uninitialized GDISK/PDISK letters and trailing record padding.
check: all sysgen.hex $(HEXPAT)
	test $$(wc -c < sysgen.com) -eq 934
	$(HEXPAT) ../../base/sysgen1.com sysgen.chk < sysgen.hex
	cmp sysgen.chk ../../base/sysgen1.com

clean:
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref sysgen.chk
