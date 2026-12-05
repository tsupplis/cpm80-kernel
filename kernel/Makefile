all: ccp.bin bdos.bin cbios.hex boot.bin loader.bin
ZXCC=zxcc
MAC=$(ZXCC) ../dev/mac.com
HEXCOM=../tools/hexcom
.PHONY: all check clean
.DELETE_ON_ERROR:

$(HEXCOM):
	$(MAKE) -C ../tools hexcom

%.hex: %.asm Makefile
	$(RM) $@
	$(MAC) $*
	test -s $@

ASM86 ?= cpm86_asm86
H862BIN ?= h862bin
%.bin: %.h86
	$(H862BIN) $< $@
%.h86: %.a86 Makefile
	rm -f $*.h86 && $(ASM86) $*
	test -s $@

# Fill the uninitialized tail of each historical slot. Reject overflow.
ccp.bin: SLOT = 2048
bdos.bin: SLOT = 3584
ccp.bin bdos.bin: %.bin: %.hex $(HEXCOM)
	$(HEXCOM) $*.raw < $<
	test -s $*.raw && test $$(wc -c < $*.raw) -le $(SLOT)
	dd if=$*.raw of=$@ bs=$(SLOT) conv=sync 2>/dev/null

check: all
	dd if=../base/movcpm1.com of=ccp.ref bs=256 skip=9 count=8 2>/dev/null
	dd if=../base/movcpm1.com of=bdos.ref bs=256 skip=17 count=14 2>/dev/null
	cmp ccp.bin ccp.ref
	cmp bdos.bin bdos.ref
	shasum -a 256 -c boot.sha

clean:
	$(RM) ccp.bin bdos.bin boot.bin loader.bin *.raw *.hex *.prn *.sym *.h86 *.lst *.ref movcpm1.com
