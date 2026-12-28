TOOLS=cls.com
TNYLPO=tnylpo
ASM80 ?= cpm_asm80
HEXCOM=pcdev_hexcom

.PHONY: all test clean
.DELETE_ON_ERROR:
all: $(TOOLS)

cls.hex: cls.asm Makefile
	$(RM) $@
	$(ASM80) cls
	test -s $@
	! LC_ALL=C grep -aEq '^[A-Z?][[:space:]0-9A-F]' cls.prn

cls.com: cls.hex
	HEXCOM_NO_PAD=1 $(HEXCOM) cls

test: all
	@set -e; mkdir -p tests/work; trap '$(RM) -r "$(CURDIR)/tests/work"' EXIT; \
	cd tests/work; \
	printf '\033E' > expected; \
	$(TNYLPO) -b ../../cls.com > actual; \
	cmp expected actual

clean:
	$(RM) -r tests/work
	$(RM) $(TOOLS) cls.hex cls.prn
