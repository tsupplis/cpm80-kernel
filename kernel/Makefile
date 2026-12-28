TNYLPO=tnylpo
MAC=$(TNYLPO) -n ../dev/mac80.com
HEXCOM=pcdev_hexcom
ASM86 ?= cpm86_asm86
GENCMD ?= cpm86_gencmd
DOSCAT ?= doscat

.PHONY: all test clean
.DELETE_ON_ERROR:
WORK = tests/work
BOOT ?= ../commands/dform/bootsect.bin
LOADER ?= ../commands/dform/loader.bin
GEOMETRY ?= ../media/diskdefs
CONFIG ?= ../media/cpm80.cfg
TOOLS ?= ../tools
PYTHON ?= python3
PRIVATE = $(WORK)/os.img $(WORK)/blank.raw $(WORK)/pce.cfg

all: cpm80.sys cpmboot.sys ccp.bin bdos.bin $(PRIVATE)

# Tests that switch systems start from the blank logical disk. Command
# suites copy os.img, which contains only the native system as CPM.SYS.
$(WORK)/blank.raw: $(BOOT) $(LOADER) $(GEOMETRY) Makefile \
                     $(TOOLS)/pack_floppy_320.py $(TOOLS)/pack_media.py
	mkdir -p $(WORK)
	$(PYTHON) -B $(TOOLS)/pack_floppy_320.py $@ --format cpm86-320 --boot $(BOOT) --loader $(LOADER)

$(WORK)/os.img: cpm80.sys $(WORK)/blank.raw $(TOOLS)/pack_floppy_order.py Makefile
	cp $(WORK)/blank.raw $@.raw
	cd $(dir $(GEOMETRY)) && cpmcp -T raw -f cpm86-320 "$(CURDIR)/$@.raw" "$(CURDIR)/$<" 0:CPM.SYS
	$(PYTHON) -B $(TOOLS)/pack_floppy_order.py twist $@.raw $@
	$(RM) $@.raw

# PCE harnesses attach writable guest copies and the ROM directory.
$(WORK)/pce.cfg: $(CONFIG) Makefile
	mkdir -p $(WORK)
	cp $< $@

%.hex: %.asm Makefile
	$(RM) $@
	$(MAC) $*
	test -s $@
	# MAC can exit successfully with undefined symbols and a partial HEX.
	test -s $*.prn
	@if grep -E '^[A-Z][[:xdigit:]]{4} ' $*.prn; then echo "$*.prn: MAC assembly errors"; exit 1; fi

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

# DOSCAT strips each input's CP/M padding. GENCMD expects the seven
# absolute modules in this order, with just one end record at the end.
NATIVE = cpm80.h86 pcports.h86 pcvideo.h86 pchdisk.h86 lineedit.h86 pcwarm.h86 zcore.h86
cpm80k.h86: $(NATIVE) Makefile
	$(DOSCAT) $(NATIVE) > cpm80k.hex
	test "$$(grep -c '^:00000001FF' cpm80k.hex)" -eq $(words $(NATIVE))
	tr -d '\r' < cpm80k.hex | grep -v '^:00000001FF$$' > $@
	printf ':00000001FF\n' >> $@
	$(RM) cpm80k.hex

# Require each source even when an old H86 exists. An implicit rule alone
# can be skipped if its A86 input has disappeared.
$(NATIVE): %.h86: %.a86 pcio.lib
zcore.h86: map80.lib
v20bios.sym: v20bios.hex
	@test -s $@ || $(MAC) v20bios

cpm80.h86: pcdisks.lib

cpm80.sys: cpm80k.h86 core80.bin
	# The cold-start copy must end before PCPORTS at 1900h.
	test $$(wc -c < core80.bin) -le 6400
	$(GENCMD) $< 8080 'CODE[A51,M0000]'
	dd if=core80.bin of=cpm80k.cmd bs=128 seek=1 conv=notrunc 2>/dev/null
	mv cpm80k.cmd $@

cpmboot.sys: cpmboot.h86
	$(GENCMD) $< 8080 'CODE[A51,M0000]'
	mv cpmboot.cmd $@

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
ccp80.bin: ccp80.com
bdos80.bin: bdos80.com
ccp.bin: SLOT = 2048
ccp80.bin: SLOT = 2304
bdos.bin bdos80.bin: SLOT = 3584
ccp.bin bdos.bin ccp80.bin bdos80.bin:
	test -s $< && test $$(wc -c < $<) -le $(SLOT)
	dd if=$< of=$@ bs=$(SLOT) conv=sync 2>/dev/null

test: all tests/test_layout.py
	@set -e; for image in $(WORK)/os.img $(WORK)/blank.raw; do \
		test "$$(wc -c < $$image)" -eq 327680 || { echo "$$image: expected 320 KiB"; exit 1; }; \
	done
	$(PYTHON) -B tests/test_layout.py $(NATIVE)
	@set -e; trap '$(MAKE) -C tests clean || exit 1' EXIT; \
	$(MAKE) -C tests all; $(MAKE) -C tests test

clean:
	$(RM) -r $(WORK)
	$(RM) ccpref.asm bdosref.asm
	$(RM) ccp80.asm bdos80.asm ccp80.com bdos80.com v20bios.com
	$(RM) cpm80.sys cpmboot.sys cpm80k.cmd cpmboot.cmd *.bin
	$(RM) ccpimg.com bdos.com bdosorg.com *.hex *.prn *.sym *.h86 *.lst *.ref movcpm1.com
