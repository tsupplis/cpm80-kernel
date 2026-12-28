TOOLS=runz80.com
TNYLPO=tnylpo
ASM80 ?= cpm_asm80
HEXCOM=pcdev_hexcom

.PHONY: all test clean
.DELETE_ON_ERROR:
all: $(TOOLS)

runz80.hex: runz80.asm Makefile
	$(RM) $@
	$(ASM80) runz80
	test -s $@
	! LC_ALL=C grep -aEq '^[A-Z?][[:space:]0-9A-F]' runz80.prn

runz80.com: runz80.hex
	HEXCOM_NO_PAD=1 $(HEXCOM) runz80

test: all
	$(TNYLPO) -n runz80.com | grep -Fx 'RUNZ80 requires CP/M-80 for NEC V20 with Z80 support.'
	@set -e; trap '$(MAKE) -C tests clean || exit 1' EXIT; \
	$(MAKE) -C tests all; $(MAKE) -C tests test

clean:
	$(RM) -r tests/work
	$(RM) $(TOOLS) runz80.hex runz80.prn
