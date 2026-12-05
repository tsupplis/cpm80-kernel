TOOLS=ver80.com
TNYLPO=tnylpo
ASM80 ?= cpm_asm80
HEXCOM=pcdev_hexcom

.PHONY: all check clean
.DELETE_ON_ERROR:
all: $(TOOLS)

ver80.hex: ver80.asm Makefile
	$(RM) $@
	$(ASM80) ver80
	test -s $@
	! LC_ALL=C grep -aEq '^[A-Z?][[:space:]0-9A-F]' ver80.prn

ver80.com: ver80.hex
	HEXCOM_NO_PAD=1 $(HEXCOM) ver80

check: all
	$(TNYLPO) -n ver80.com | grep -Fx 'CP/M BDOS Version (2.2)'

clean:
	$(RM) $(TOOLS) ver80.hex ver80.prn
