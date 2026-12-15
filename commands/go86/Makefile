TOOLS=go86.com
TNYLPO=tnylpo
ASM80 ?= cpm_asm80
HEXCOM=pcdev_hexcom

.PHONY: all check clean
.DELETE_ON_ERROR:
all: $(TOOLS)

go86.hex: go86.asm Makefile
	$(RM) $@
	$(ASM80) go86
	test -s $@
	! LC_ALL=C grep -aEq '^[A-Z?][[:space:]0-9A-F]' go86.prn

go86.com: go86.hex
	HEXCOM_NO_PAD=1 $(HEXCOM) go86

check: all
	$(TNYLPO) -n go86.com | grep -Fx 'GO86 requires CP/M-80 with warm restart support.'

clean:
	$(RM) $(TOOLS) go86.hex go86.prn
