SIZES = 320 720 1440
OS_IMGS = $(foreach s,$(SIZES),cpm80-$(s).img)
DEV_IMGS = $(foreach s,$(SIZES),cpm80-$(s)-dev.img)
OS_CMDS = asm80 cls ddt80 dump ed edix help80 hexcom load pip stat submit xsub dform hdmaint ver80 runz80 more go86
OS_FILES = $(foreach c,$(OS_CMDS),../commands/$(c)/$(c).com) ../commands/help80/help80.hlp ../commands/go80/go80.cmd
DEV_CMDS = asm80 ed hexcom pip submit
DEV_FILES = ../kernel/cpmboot.sys $(wildcard ../dev/*.com ../dev/*.rel) ../dev/bcload $(foreach c,$(DEV_CMDS),../commands/$(c)/$(c).com)
PYTHON ?= python3
TWIST = $(PYTHON) ../tools/pack_floppy_order.py

.PHONY: all test clean
.DELETE_ON_ERROR:
all: $(OS_IMGS) $(DEV_IMGS)

# Format one empty image per geometry. Each disk recipe populates its own copy.
BOOT = ../commands/dform/bootsect.bin
LOADER = ../commands/dform/loader.bin
PACK = $(PYTHON) -B ../tools/pack_media.py
MEDIA_INPUTS = Makefile diskdefs ../tools/pack_media.py $(BOOT) $(LOADER)

blank320.tmp: $(MEDIA_INPUTS) ../tools/pack_floppy_320.py
	$(PACK) blank $@ --size 320
	mkfs.cpm -f cpm86-320 $@
	$(PYTHON) -B ../tools/pack_floppy_320.py $@ --formatted --format cpm86-320 \
	    --boot $(BOOT) --loader $(LOADER)

blank720.tmp blank1440.tmp: blank%.tmp: $(MEDIA_INPUTS)
	$(PACK) blank $@ --size $*
	mkfs.cpm -f cpm86-$* $@
	$(PACK) install $@ --size $* --boot $(BOOT) --loader $(LOADER)

$(addsuffix .tmp,$(OS_IMGS)): cpm80-%.img.tmp: blank%.tmp ../kernel/cpm80.sys ../kernel/cpmboot.sys $(OS_FILES)
	cp $< $@
	cpmcp -T raw -f cpm86-$* $@ ../kernel/cpm80.sys 0:CPM.SYS
	cpmcp -T raw -f cpm86-$* $@ ../kernel/cpmboot.sys $(OS_FILES) 0:

$(addsuffix .tmp,$(DEV_IMGS)): cpm80-%-dev.img.tmp: blank%.tmp $(DEV_FILES)
	cp $< $@
	cpmcp -T raw -f cpm86-$* $@ $(DEV_FILES) 0:

cpm80-320.img cpm80-320-dev.img: %: %.tmp ../tools/pack_floppy_order.py
	$(TWIST) twist $< $@

$(filter-out cpm80-320%,$(OS_IMGS) $(DEV_IMGS)): %: %.tmp
	cp $< $@

# Read back the shipped files with the same disk definition used to pack them.
READBACK = ../kernel/cpm80.sys ../commands/edix/edix.com ../commands/runz80/runz80.com ../commands/pip/pip.com
test: all tests/test_media.py ../tests/test_cpmboot.py cpm80.cfg ../commands/dform/boottrk.bin $(READBACK)
	dd if=cpm80-320.img bs=4096 count=1 2>/dev/null | cmp - ../commands/dform/boottrk.bin
	@set -e; tmp=tests/work; mkdir -p $$tmp; trap '$(RM) -r tests/work' EXIT; \
	export PYTHONPATH="$(abspath ../tests)" TMPDIR="$(CURDIR)/$$tmp" PYTHONOPTIMIZE=0; \
	$(TWIST) untwist cpm80-320.img $$tmp/logical.img; \
	for source in $(READBACK); do \
		name=$$(basename "$$source"); if test "$$name" = cpm80.sys; then name=cpm.sys; fi; \
		cpmcp -T raw -f cpm86-320 $$tmp/logical.img 0:$$name $$tmp/actual; \
		cmp "$$source" $$tmp/actual; \
	done; \
	for size in $(SIZES); do $(PYTHON) -B tests/test_media.py $$size; done; \
	$(PYTHON) -B tests/test_media.py 320 --minimum

clean:
	$(RM) -r tests/work
	$(RM) $(OS_IMGS) $(DEV_IMGS) $(addsuffix .tmp,$(OS_IMGS) $(DEV_IMGS))
	$(RM) blank320.tmp blank720.tmp blank1440.tmp
