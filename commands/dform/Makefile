TOOLS=dform.com
TNYLPO=tnylpo
MAC=$(TNYLPO) -n ../../dev/mac80.com
HEXCOM=pcdev_hexcom
ASM86 ?= cpm86_asm86
H862BIN ?= pcdev_h862bin

.PHONY: all test clean
.DELETE_ON_ERROR:
all: $(TOOLS)

KERNEL ?= ../../kernel/tests/work
export TEST_DISKS = $(abspath $(KERNEL))
test: all $(KERNEL)/os.img $(KERNEL)/pce.cfg ../../tests/test_cpmboot.py
	tail -c 4096 dform.com | cmp - boottrk.bin
	@set -e; mkdir -p tests/work; trap '$(RM) -r tests/work' EXIT; \
	export TMPDIR="$(CURDIR)/tests/work" PYTHONOPTIMIZE=0; \
	mkdir -p tests/work/commands/dform tests/work/dev; \
	cp Makefile dform.asm bootsect.a86 loader.a86 tests/work/commands/dform; \
	cp ../../dev/mac80.com tests/work/dev; \
	$(MAKE) -C tests/work/commands/dform all; \
	for file in bootsect.bin loader.bin boottrk.bin dform.com; do cmp $$file tests/work/commands/dform/$$file; done; \
	for size in 320 720 1440; do python3 -B ../../tests/test_cpmboot.py --dform $$size; done

dform.hex: dform.asm Makefile
	$(RM) $@
	$(MAC) dform
	test -s $@
	! LC_ALL=C grep -aEq '^[A-Z?][[:space:]0-9A-F]' dform.prn

dform.com: dform.hex boottrk.bin Makefile
	test $$(wc -c < boottrk.bin) -eq 4096
	HEXCOM_NO_PAD=1 $(HEXCOM) dform
	cat boottrk.bin >> $@

.INTERMEDIATE: bootsect.h86 loader.h86
bootsect.h86 loader.h86: %.h86: %.a86 Makefile
	$(RM) $@
	$(ASM86) $*
	test -s $@

bootsect.bin loader.bin: %.bin: %.h86
	$(H862BIN) $< $@

# DFORM adjusts the two geometry bytes at 510 and 511 for each format.
boottrk.bin: bootsect.bin loader.bin Makefile
	@test -s bootsect.bin && test "$$(wc -c < bootsect.bin)" -le 510
	@test -s loader.bin && test "$$(wc -c < loader.bin)" -le 1792
	dd if=/dev/zero bs=4096 count=1 | LC_ALL=C tr '\000' '\345' > $@
	dd if=bootsect.bin of=$@ bs=1 conv=notrunc 2>/dev/null
	printf '\001' | dd of=$@ bs=1 seek=511 conv=notrunc 2>/dev/null
	dd if=loader.bin of=$@ bs=1 seek=2304 conv=notrunc 2>/dev/null

clean:
	$(RM) -r tests/work
	$(RM) $(TOOLS) *.h86 *.lst *.bin *.hex *.prn *.sym
