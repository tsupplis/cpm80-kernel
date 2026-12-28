TOOLS=cpmove.com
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

# The relocator is a component, without a runnable system appended.
test: all
	test "$$(wc -c < cpmove.com)" -eq 671
	test "$$(od -An -tx1 -N3 cpmove.com | tr -d ' ')" = c32c01

clean:
	$(RM) -r tests/work
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref
