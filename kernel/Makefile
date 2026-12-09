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

# MAC supports MACLIB for definitions. Prefix the maintained source with
# its load origin when assembling the standalone system.
# bdos.asm adds 0800h to its origin, so it starts 0800h below dosbase.
ccp80.asm: ccp.asm Makefile
bdos80.asm: bdos.asm Makefile
ccp80.asm:
	(printf '\tmaclib map80\r\n\torg ccpbase\r\n' && cat $<) > $@
bdos80.asm:
	(printf '\tmaclib map80\r\n\torg dosbase-0800h\r\n' && cat $<) > $@

ccp80.hex: ccp.asm map80.lib
bdos80.hex: bdos.asm map80.lib
v20bios.hex cpm80.h86: map80.lib

# The native CMD entry is at 2500h. The cold-start copy of the 8080
# system occupies the start of the group, after its 128-byte file header.
core80.bin: ccp80.bin bdos80.bin v20bios.com v20bios.sym
	test -s v20bios.com
	# The HD allocation vectors are the last BIOS storage and must end at FFFFh.
	awk '{sub(/\r$$/,""); for(i=2;i<=NF;i++) if($$i=="HDALV") a=$$(i-1)} END {exit !(a!="" && a<="FC00")}' v20bios.sym
	cat $(filter-out %.sym,$^) > $@

# Join the separately assembled absolute native modules for GENCMD.
# Each H86 has its own end record and CP/M EOF padding.
cpm80k.h86: cpm80.h86 pcvideo.h86 pchdisk.h86 lineedit.h86 zcore.h86 ../tools/build_kernel_hex.py
	python3 ../tools/build_kernel_hex.py $(filter %.h86,$^) > $@

cpm80.h86 pcvideo.h86 pchdisk.h86 lineedit.h86: pcio.lib
pcvideo.h86 lineedit.h86 v20bios.hex: bdosusr.lib
# Export the live user byte from the assembled V20 BDOS. MAC emits its
# symbol map alongside the HEX file. Recover it if removed independently.
bdos80.sym: bdos80.hex
ccp80.sym: ccp80.hex
bdos80.sym ccp80.sym:
	@test -s $@ || $(MAC) $(basename $@)
bdosusr.lib: bdos80.sym ccp80.sym ../tools/build_bdos_bindings.awk
	awk -f ../tools/build_bdos_bindings.awk bdos80.sym ccp80.sym > $@

zcore.h86: z80bios.lib pcio.lib map80.lib
v20bios.sym: v20bios.hex
	@test -s $@ || $(MAC) v20bios
z80bios.lib: v20bios.sym
	awk '{sub(/\r$$/,""); for(i=2;i<=NF;i++) if($$i=="NATIVE") {print "bionative equ 0"$$(i-1)"h"; found++}} END {if(found!=1)exit 1}' $< > $@.tmp
	mv $@.tmp $@

cpm80.h86: pcdisks.lib

cpm80.sys: cpm80k.h86 core80.bin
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
	$(RM) bdosusr.lib z80bios.lib
	$(RM) ccp80.asm bdos80.asm ccp80.com bdos80.com v20bios.com
	$(RM) cpm80.sys cpmboot.sys cpm80k.cmd cpmboot.cmd *.bin
	$(RM) ccpimg.com bdos.com bdosorg.com *.hex *.prn *.sym *.h86 *.lst *.ref movcpm1.com
