TOOLS=hexcom.com
TNYLPO=tnylpo
MAC=$(TNYLPO) -n ../../dev/mac80.com

.PHONY: all check clean
.DELETE_ON_ERROR:
all: $(TOOLS)

HEXCOM=pcdev_hexcom

%.hex: %.asm ../../dev/mac80.com Makefile
	$(RM) $@
	$(MAC) $*
	test -s $@

%.com: %.hex
	HEXCOM_NO_PAD=1 $(HEXCOM) $*

check: all
# HEXCOM 3.0 with checked conversion and deferred COM replacement.
	@echo "ac2d4add1d19544361e1bc4c5c958431a7722ccf827211056e835b68783a849e  $(TOOLS)" | shasum -a 256 -c -

clean:
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref
