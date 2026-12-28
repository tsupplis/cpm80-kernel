TOOLS=sysgen.com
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

test: all sysgen.hex
	test $$(wc -c < sysgen.com) -eq 934

clean:
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref sysgen.chk
