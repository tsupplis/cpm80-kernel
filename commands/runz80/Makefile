TOOLS=runz80.com
TNYLPO=tnylpo
ASM80 ?= cpm_asm80
HEXCOM=pcdev_hexcom

.PHONY: all check clean
.DELETE_ON_ERROR:
all: $(TOOLS)

runz80.hex: runz80.asm Makefile
	$(RM) $@
	$(ASM80) runz80
	test -s $@
	! LC_ALL=C grep -aEq '^[A-Z?][[:space:]0-9A-F]' runz80.prn

runz80.com: runz80.hex
	HEXCOM_NO_PAD=1 $(HEXCOM) runz80

check: all
	$(TNYLPO) -n runz80.com | grep -Fx 'RUNZ80 requires CP/M-80 for NEC V20 with Z80 support.'

clean:
	$(RM) $(TOOLS) runz80.hex runz80.prn
