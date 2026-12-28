TOOLS=dump.com
TNYLPO=tnylpo
MAC=$(TNYLPO) -n ../../dev/mac80.com

.PHONY: all test clean
.DELETE_ON_ERROR:
all: $(TOOLS)

HEXCOM=pcdev_hexcom

%.hex: %.asm Makefile
	$(RM) $@
	$(MAC) $*
	test -s $@

%.com: %.hex
	HEXCOM_NO_PAD=1 $(HEXCOM) $*

test: all
	@set -e; mkdir -p tests/work; trap '$(RM) -r "$(CURDIR)/tests/work"' EXIT; \
	cd tests/work; \
	$(TNYLPO) -b ../../dump.com missing.dat > output; \
	grep -Fx 'NO INPUT FILE PRESENT ON DISK' output

clean:
	$(RM) -r tests/work
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref
