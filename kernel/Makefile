TNYLPO=tnylpo
MAC=$(TNYLPO) -n ../dev/mac80.com
HEXCOM=pcdev_hexcom
ASM86 ?= cpm86_asm86
H862BIN ?= pcdev_h862bin
GENCMD ?= cpm86_gencmd

.PHONY: all check clean
.DELETE_ON_ERROR:
all: cpm80.sys ccp.bin bdos.bin boot.bin loader.bin

%.hex: %.asm Makefile
	$(RM) $@
	$(MAC) $*
	test -s $@

# MAC has no conditional symbol definitions. Supply the build choice
# explicitly for the historical and PC assemblies, independent of ORG.
ccpref.asm ccp80.asm: ccp.asm Makefile
bdosref.asm bdos80.asm: bdos.asm Makefile
ccpref.asm bdosref.asm:
	(printf 'pcport equ 0\r\n' && cat $<) > $@
ccp.hex: ccpref.hex
bdos.hex: bdosref.hex
ccp.hex bdos.hex:
	cp $< $@

# bdos.asm adds 0800h to its origin.
ccp80.asm:
	(printf 'pcport equ 1\r\n\tmaclib map80\r\n\torg ccpbase\r\n' && cat $<) > $@
bdos80.asm:
	(printf 'pcport equ 1\r\n\tmaclib map80\r\n\torg dosbase-0800h\r\n' && cat $<) > $@

ccp80.hex: ccp.asm map80.lib
bdos80.hex: bdos.asm map80.lib
v20bios.hex cpm80.h86: map80.lib

# The native CMD entry is at 2500h. The cold-start copy of the 8080
# system occupies the start of the group, after its 128-byte file header.
core80.bin: ccp80.bin bdos80.bin v20bios.com v20bios.sym
	test -s v20bios.com
	# Check the public gates and the last two 512-byte allocation vectors.
	awk '{sub(/\r$$/,""); for(i=2;i<=NF;i++) { \
	    if($$i=="HDALV") a=$$(i-1); \
	    if($$i=="GATEOFF") g=$$(i-1); \
	    if($$i=="STUBOFF") s=$$(i-1) \
	}} END {if(a=="" || a>"FC00" || g!="0000" || s!="0000") \
	    {print "CBIOS layout exceeds memory or disagrees with map80.lib"; exit 1}}' v20bios.sym
	cat $(filter-out %.sym,$^) > $@

# Join the separately assembled absolute native modules for GENCMD.
# Each H86 has its own end record and CP/M EOF padding.
cpm80k.h86: cpm80.h86 pcvideo.h86 pchdisk.h86 lineedit.h86 pcwarm.h86 zcore.h86 ../tools/build_kernel_hex.py
	python3 ../tools/build_kernel_hex.py $(filter %.h86,$^) > $@

cpm80.h86 pcvideo.h86 pchdisk.h86 lineedit.h86 pcwarm.h86: pcio.lib

zcore.h86: pcio.lib map80.lib
v20bios.sym: v20bios.hex
	@test -s $@ || $(MAC) v20bios

cpm80.h86: pcdisks.lib

cpm80.sys: cpm80k.h86 core80.bin
	# The cold-start copy must end before PCWARM at 1B00h.
	test $$(wc -c < core80.bin) -le 6912
	$(GENCMD) $< 8080 'CODE[A51,M0000]'
	dd if=core80.bin of=cpm80k.cmd bs=128 seek=1 conv=notrunc 2>/dev/null
	mv cpm80k.cmd $@

cpmboot.sys: cpmboot.h86
	$(GENCMD) $< 8080 'CODE[A51,M0000]'
	mv cpmboot.cmd $@

%.bin: %.h86
	$(H862BIN) $< $@
%.h86: %.a86 Makefile
	$(RM) $@
	$(ASM86) $*
	test -s $@

# MAC assembles CCP at zero. HEXCOM accepts addresses from 0100h.
# Shift the record address by one page and compensate its checksum.
# The data field (including every assembled instruction) is copied verbatim.
ccpimg.hex: ccp.hex Makefile
	perl -pe 'if (/^:(?!00)([0-9A-F]{2})(0[0-7])([0-9A-F]{2}00)([0-9A-F]*)([0-9A-F]{2})\r?$$/) { \
	    $$_ = sprintf(":%s%02X%s%s%02X\n", $$1, hex($$2)+1, $$3, $$4, (hex($$5)-1)&255); \
	} elsif (/^:(?!00)/) { die "Unexpected CCP data record at line $$.\n" }' $< > $@

%.com: %.hex Makefile
	HEXCOM_NO_PAD=1 $(HEXCOM) $*

# Fill reserved tail bytes to the historical module slot size.
ccp.bin: ccpimg.com
bdos.bin: bdos.com
bdosorg.bin: bdosorg.com
ccp80.bin: ccp80.com
bdos80.bin: bdos80.com
ccp.bin: SLOT = 2048
ccp80.bin: SLOT = 2304
bdos.bin bdosorg.bin bdos80.bin: SLOT = 3584
ccp.bin bdos.bin bdosorg.bin ccp80.bin bdos80.bin:
	test -s $< && test $$(wc -c < $<) -le $(SLOT)
	dd if=$< of=$@ bs=$(SLOT) conv=sync 2>/dev/null

check: all bdosorg.bin
	dd if=../base/movcpm1.com of=ccp.ref bs=256 skip=9 count=8 2>/dev/null
	dd if=../base/movcpm1.com of=bdos.ref bs=256 skip=17 count=14 2>/dev/null
	cmp bdosorg.bin bdos.ref
	cmp ccp.bin ccp.ref
	@echo "c2915c94060aace149b5b9f6e9f0cbbaed9e05906aaf379d46141b1144185d1a  bdos.bin" | shasum -a 256 -c -
	shasum -a 256 -c boot.sha

clean:
	$(RM) ccpref.asm bdosref.asm
	$(RM) ccp80.asm bdos80.asm ccp80.com bdos80.com v20bios.com
	$(RM) cpm80.sys cpmboot.sys cpm80k.cmd cpmboot.cmd *.bin
	$(RM) ccpimg.com bdos.com bdosorg.com *.hex *.prn *.sym *.h86 *.lst *.ref movcpm1.com
