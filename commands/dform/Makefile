TOOLS=dform.com
TNYLPO=tnylpo
MAC=$(TNYLPO) -n ../../dev/mac80.com
HEXCOM=pcdev_hexcom

.PHONY: all check clean
.DELETE_ON_ERROR:
all check: $(TOOLS)
	tail -c 4096 dform.com | cmp - boottrk.dat

dform.hex: dform.asm Makefile
	$(RM) $@
	$(MAC) dform
	test -s $@
	! LC_ALL=C grep -aEq '^[A-Z?][[:space:]0-9A-F]' dform.prn

dform.com: dform.hex boottrk.dat Makefile
	test $$(wc -c < boottrk.dat) -eq 4096
	HEXCOM_NO_PAD=1 $(HEXCOM) dform
	cat boottrk.dat >> $@

clean:
	$(RM) $(TOOLS) *.bin *.hex *.prn *.sym
