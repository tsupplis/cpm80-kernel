TOOLS=ddt80.com
TNYLPO=tnylpo
MAC=$(TNYLPO) -n ../../dev/mac80.com
RMAC=$(TNYLPO) ../../dev/rmac80.com
LINK80=$(TNYLPO) ../../dev/link80.com

.PHONY: all test clean
.DELETE_ON_ERROR:
all: $(TOOLS)

HEXPAT=pcdev_hexpat

%.hex: %.asm Makefile
	$(RM) $@
	$(MAC) $*
	test -s $@

%.rel: %.asm Makefile
	$(RM) $@
	$(RMAC) $*
	test -s $@

ddt80.spr: ddt1asm.rel ddt2mon.rel
	$(RM) $@
	# LINK treats readable stdin (including EOF) as a user abort.
	mkfifo $@.in
	trap '$(RM) $@.in' 0; $(LINK80) 'ddt80.spr=ddt1asm,ddt2mon[OS]' <> $@.in
	test -s $@

ddt80.com: ddt80.spr ddt0mov.hex
	$(HEXPAT) $< $@ < ddt0mov.hex

test: all
	@set -e; mkdir -p tests/work; trap '$(RM) -r "$(CURDIR)/tests/work"' EXIT; \
	cd tests/work; \
	printf 'g0\r' | $(TNYLPO) -b ../../ddt80.com > output; \
	grep -F 'DDT VERS 2.2' output; \
	grep -F -- '-g0' output

clean:
	$(RM) -r tests/work
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref *.rel *.spr *.spr.in
