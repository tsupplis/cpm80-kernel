TOOLS=xsub.com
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

xsub1.spr: xsub1.rel
	$(RM) $@
	# LINK treats readable stdin (including EOF) as a user abort.
	mkfifo $@.in
	trap '$(RM) $@.in' 0; $(LINK80) 'xsub1.spr=xsub1[OS]' <> $@.in
	test -s $@

xsub.com: xsub1.spr xsub0.hex
	$(HEXPAT) $< $@ < xsub0.hex

check: all
# SHA-256 of the queue-drive-aware build
	@echo "5ed69b278f1569358e50602fb10ebd622976c73198debbd488c6f2697acd42ff  $(TOOLS)" | shasum -a 256 -c -

clean:
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref *.rel *.spr *.spr.in
