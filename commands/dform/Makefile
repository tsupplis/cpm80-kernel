TOOLS=dform.com
TNYLPO=tnylpo
MAC=$(TNYLPO) -n ../../dev/mac80.com
HEXCOM=pcdev_hexcom
ASM86 ?= cpm86_asm86
H862BIN ?= pcdev_h862bin

.PHONY: all check clean
.DELETE_ON_ERROR:
all check: $(TOOLS)
	tail -c 4096 dform.com | cmp - boottrk.bin

dform.hex: dform.asm Makefile
	$(RM) $@
	$(MAC) dform
	test -s $@
	! LC_ALL=C grep -aEq '^[A-Z?][[:space:]0-9A-F]' dform.prn

dform.com: dform.hex boottrk.bin Makefile
	test $$(wc -c < boottrk.bin) -eq 4096
	HEXCOM_NO_PAD=1 $(HEXCOM) dform
	cat boottrk.bin >> $@

%.h86: %.a86 Makefile
	$(RM) $@
	$(ASM86) $*
	test -s $@

%.bin: %.h86
	$(H862BIN) $< $@

# DFORM adjusts the two geometry bytes at 510 and 511 for each format.
boottrk.bin: bootsect.bin loader.bin Makefile
	@test -s bootsect.bin && test "$$(wc -c < bootsect.bin)" -le 510
	@test -s loader.bin && test "$$(wc -c < loader.bin)" -le 1792
	python3 -c "import sys; sys.stdout.buffer.write(b'\xe5' * 4096)" > $@
	dd if=bootsect.bin of=$@ bs=1 conv=notrunc 2>/dev/null
	printf '\001' | dd of=$@ bs=1 seek=511 conv=notrunc 2>/dev/null
	dd if=loader.bin of=$@ bs=1 seek=2304 conv=notrunc 2>/dev/null

clean:
	$(RM) $(TOOLS) *.h86 *.lst *.bin *.hex *.prn *.sym
