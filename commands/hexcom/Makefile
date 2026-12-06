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
# HEXCOM.COM in cpm3-s.zip has 21 zero padding bytes after its program.
	@echo "b478ff79a913da3c2146a7ab5abcbcad4cb303dc5987b541c7f3fea5f912d57f  $(TOOLS)" | shasum -a 256 -c -

clean:
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref
