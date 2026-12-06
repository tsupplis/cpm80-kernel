TOOLS=ddt80.com
TNYLPO=tnylpo
MAC=$(TNYLPO) -n ../../dev/mac80.com
RMAC=$(TNYLPO) ../../dev/rmac80.com
LINK80=$(TNYLPO) ../../dev/link80.com

.PHONY: all check clean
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

check: all
# SHA-256 of ddt.com in cpm22bin_unix.zip
	@echo "e826b7873b0cdbb9638eab78dc39562512155fd601ac0799e6087d7af105c980  $(TOOLS)" | shasum -a 256 -c -

clean:
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref *.rel *.spr *.spr.in
