TOOLS=dump.com
TNYLPO=tnylpo
MAC=$(TNYLPO) -n ../../dev/mac80.com

.PHONY: all check clean
.DELETE_ON_ERROR:
all: $(TOOLS)

HEXCOM=pcdev_hexcom

%.hex: %.asm Makefile
	$(RM) $@
	$(MAC) $*
	test -s $@

%.com: %.hex
	HEXCOM_NO_PAD=1 $(HEXCOM) $*

check: all
# SHA-256 of dump.com in cpm22bin_unix.zip
	@echo "79be409cd9548ff4a89d8a411de01a8ccb2607cd95434ea3e1481ec05954f61d  $(TOOLS)" | shasum -a 256 -c -

clean:
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref
