TOOLS=dform.com
TNYLPO=tnylpo
MAC=$(TNYLPO) -n ../../dev/mac80.com
HEXCOM=pcdev_hexcom
KERNEL=../../kernel

.PHONY: all check clean
.DELETE_ON_ERROR:
all: $(TOOLS)

dform.hex: dform.asm Makefile
	$(RM) $@
	$(MAC) dform
	test -s $@
	! LC_ALL=C grep -aEq '^[A-Z?][[:space:]0-9A-F]' dform.prn

$(KERNEL)/boot.bin: $(KERNEL)/boot.a86 $(KERNEL)/Makefile
	$(MAKE) -C $(KERNEL) boot.bin

$(KERNEL)/loader.bin: $(KERNEL)/loader.a86 $(KERNEL)/Makefile
	$(MAKE) -C $(KERNEL) loader.bin

boottrk.bin: $(KERNEL)/boot.bin $(KERNEL)/loader.bin Makefile
	test $$(wc -c < $(KERNEL)/boot.bin) -le 510
	test $$(wc -c < $(KERNEL)/loader.bin) -le 1792
	perl -e 'print chr(0xe5) x 4096' > $@
	dd if=$(KERNEL)/boot.bin of=$@ bs=1 conv=notrunc 2>/dev/null
	printf '\001' | dd of=$@ bs=1 seek=511 conv=notrunc 2>/dev/null
	dd if=$(KERNEL)/loader.bin of=$@ bs=256 seek=9 conv=notrunc 2>/dev/null

dform.com: dform.hex boottrk.bin
	HEXCOM_NO_PAD=1 $(HEXCOM) dform
	cat boottrk.bin >> $@

check: all
	tail -c 4096 dform.com | cmp - boottrk.bin
	test $$(wc -c < boottrk.bin) -eq 4096

clean:
	$(RM) $(TOOLS) *.bin *.hex *.prn *.sym
