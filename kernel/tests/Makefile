# Preserve the original CCP/BDOS comparisons and check every module by
# rebuilding it in isolation. Only the inputs named below enter each copy.
.PHONY: all test clean
TMP = work/tmp
MAC ?= ../../dev/mac80.com
REFERENCE ?= ../../base/movcpm1.com
MODULES = ccp80.hex bdos80.hex v20bios.hex cpm80.h86 pcports.h86 pcwarm.h86 \
          pchdisk.h86 pcvideo.h86 lineedit.h86 zcore.h86 cpmboot.sys

all: $(TMP)/original/bdosorg.bin

$(TMP)/original/bdosorg.bin: bdosorg.asm $(MAC) Makefile
	mkdir -p $(@D)
	cp $< $(@D)
	cd $(@D) && tnylpo -n $(abspath $(MAC)) bdosorg
	cd $(@D) && HEXCOM_NO_PAD=1 pcdev_hexcom bdosorg
	test -s $(@D)/bdosorg.com && test $$(wc -c < $(@D)/bdosorg.com) -le 3584
	dd if=$(@D)/bdosorg.com of=$@ bs=3584 conv=sync 2>/dev/null

.PHONY: $(MODULES)
ccp80.hex: ../ccp.asm ../map80.lib
bdos80.hex: ../bdos.asm ../map80.lib
v20bios.hex: ../v20bios.asm ../map80.lib
cpm80.h86: ../cpm80.a86 ../map80.lib ../pcio.lib ../pcdisks.lib
pcports.h86: ../pcports.a86 ../pcio.lib
pcwarm.h86: ../pcwarm.a86 ../pcio.lib
pchdisk.h86: ../pchdisk.a86 ../pcio.lib
pcvideo.h86: ../pcvideo.a86 ../pcio.lib
lineedit.h86: ../lineedit.a86 ../pcio.lib
zcore.h86: ../zcore.a86 ../pcio.lib ../map80.lib
cpmboot.sys: ../cpmboot.a86
$(MODULES): ../Makefile
	mkdir -p $(TMP)/$@/kernel
	cp $^ $(TMP)/$@/kernel/
	$(MAKE) -C $(TMP)/$@/kernel MAC="tnylpo -n $(abspath $(MAC))" $@
	test -s ../$@ && cmp ../$@ $(TMP)/$@/kernel/$@
	@echo "PASS isolated $@"

test: all $(MODULES) $(REFERENCE)
	dd if=$(REFERENCE) of=$(TMP)/ccp.ref bs=256 skip=9 count=8 2>/dev/null
	dd if=$(REFERENCE) of=$(TMP)/bdos.ref bs=256 skip=17 count=14 2>/dev/null
	cmp $(TMP)/original/bdosorg.bin $(TMP)/bdos.ref
	cmp ../ccp.bin $(TMP)/ccp.ref

clean:
	$(RM) -r $(TMP)
