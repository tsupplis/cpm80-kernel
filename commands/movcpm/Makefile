TOOLS=cpmove.com
ZXCC=zxcc
MAC=$(ZXCC) ../../dev/mac.com

.PHONY: all check clean
.DELETE_ON_ERROR:
all: $(TOOLS)

HEXCOM=../../tools/hexcom

$(HEXCOM):
	$(MAKE) -C ../../tools $(@F)

%.hex: %.asm Makefile
	$(RM) $@
	$(MAC) $*
	test -s $@

%.com: %.hex $(HEXCOM)
	$(HEXCOM) $@ < $<

# The first 671 bytes of MOVCPM.COM contain the assembled relocator.
check: all
	dd if=../../base/movcpm.com of=cpmove.ref bs=1 count=671 2>/dev/null
	cmp cpmove.com cpmove.ref

clean:
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref
