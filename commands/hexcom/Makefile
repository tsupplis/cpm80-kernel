TOOLS=hexcom.com
TNYLPO=tnylpo
MAC=$(TNYLPO) -n ../../dev/mac80.com

.PHONY: all test clean
.DELETE_ON_ERROR:
all: $(TOOLS)

HEXCOM=pcdev_hexcom

%.hex: %.asm ../../dev/mac80.com Makefile
	$(RM) $@
	$(MAC) $*
	test -s $@

%.com: %.hex
	HEXCOM_NO_PAD=1 $(HEXCOM) $*

test: all
	@set -e; mkdir -p tests/work; trap '$(RM) -r "$(CURDIR)/tests/work"' EXIT; \
	cd tests/work; \
	printf ':030100003E42C9B3\r\n:0000000000\r\n\032' > tiny.hex; \
	$(TNYLPO) -b ../../hexcom.com tiny; \
	printf '\076\102\311' | dd bs=128 conv=sync 2>/dev/null > expected; \
	cmp expected tiny.com

clean:
	$(RM) -r tests/work
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref
