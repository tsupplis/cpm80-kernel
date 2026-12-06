TOOLS=sysgen.com
TNYLPO=tnylpo
MAC=$(TNYLPO) -n ../../dev/mac80.com

.PHONY: all check clean
.DELETE_ON_ERROR:
all: $(TOOLS)

HEXCOM=pcdev_hexcom
HEXPAT=pcdev_hexpat

%.hex: %.asm Makefile
	$(RM) $@
	$(MAC) $*
	test -s $@

%.com: %.hex
	HEXCOM_NO_PAD=1 $(HEXCOM) $*

# Only the emitted addresses are comparable. The original includes
# uninitialized GDISK/PDISK letters and trailing record padding.
check: all sysgen.hex
	test $$(wc -c < sysgen.com) -eq 934
	$(HEXPAT) ../../base/sysgen1.com sysgen.chk < sysgen.hex
	cmp sysgen.chk ../../base/sysgen1.com

clean:
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref sysgen.chk
