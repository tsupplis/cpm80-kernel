TOOLS=pip.com

.PHONY: all check clean
.DELETE_ON_ERROR:
all: $(TOOLS)

HEXCOM=pcdev_hexcom

ISIS ?= isis
PLM80 = :F1:plm80
ifdef PLM80DIR
export ISIS_F4 := $(PLM80DIR)
PLM80 = :F4:plm80
endif

%.obj: %.plm Makefile
	$(RM) $@
	$(ISIS) $(PLM80) $< optimize debug 'workfiles(:F0:,:F0:)'
	test -s $@
	grep -Eiq 'PL/M-?80.*V3\.1' $*.lst
	grep -Eiq '^[[:space:]]*0 PROGRAM ERROR' $*.lst

%.obj: %.asm Makefile
	$(RM) $@
	$(ISIS) :F2:asm80 $<
	test -s $@
	grep -Eiq 'ASSEMBLY COMPLETE,[[:space:]]*0 ERROR|ASSEMBLY COMPLETE,[[:space:]]*NO ERROR' $*.lst

pip.mod: pip.obj mcd80p.obj
	$(RM) $@
	$(ISIS) :F3:link 'pip.obj,mcd80p.obj,:F3:plm80.lib' to $@
	test -s $@

%.abs: %.mod Makefile
	$(RM) $@
	$(ISIS) :F3:locate $< to $@ 'code(0100h)'
	test -s $@

%.hex: %.abs Makefile
	$(RM) $@
	$(ISIS) :F3:objhex $< to $@
	test -s $@

# The DRI overlays address the published PL/M-80 3.1 image.
pipfix.hex: pipfix.asm Makefile
	$(RM) $@
	tnylpo -n ../../dev/mac80.com pipfix
	test -s $@

pip.com: pip.hex pipfix.hex
	HEXCOM_NO_PAD=1 $(HEXCOM) pip
	mv pip.com pip.bin
	@echo "7bb0ed1d9aed5bf6ff41dfbb74b909feae49d66bedc7445ab48365fbdda87b38  pip.bin" | shasum -a 256 -c -
	pcdev_hexpat pip.bin $@ < pipfix.hex

check: all
# Unix distribution with DRI patches 04, 05 and 06.
	@echo "289ec671d59dbf3150a1808b7a90ddd00c28fa7f5967492c7b18a327ee512db1  $(TOOLS)" | shasum -a 256 -c -

clean:
	$(RM) $(TOOLS) *.hex *.prn *.sym *.ref *.obj *.abs *.mod *.lst pip.bin
