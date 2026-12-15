.PHONY: all check clean kernel commands
all: media
kernel commands:
	$(MAKE) -C $@ all
check: all
	$(MAKE) -C kernel check
	$(MAKE) -C commands check
clean:
	$(MAKE) -C kernel clean
	$(MAKE) -C commands clean
	$(MAKE) -C media clean
	$(RM) $(OS_IMGS) $(DEV_IMGS) disks.zip disks.tmp.zip

SIZES = 320 720 1440
OS_IMGS = $(foreach s,$(SIZES),cpm80-$(s).img)
DEV_IMGS = $(foreach s,$(SIZES),cpm80-$(s)-dev.img)

.PHONY: media images dist test test-320 test-720 test-1440
media: kernel commands
	$(MAKE) -C kernel cpmboot.sys
	$(MAKE) -C media
	@dd if=media/cpm80-320.img bs=4096 count=1 2>/dev/null | cmp - commands/dform/boottrk.dat || \
	    { echo "DFORM boot track differs. See BUILD.md."; exit 1; }

images: media
	$(MAKE) $(OS_IMGS) $(DEV_IMGS)

$(addprefix media/,$(OS_IMGS) $(DEV_IMGS)): | media
	@test -s $@

$(OS_IMGS) $(DEV_IMGS): %: media/%
	cp $< $@

dist: images
	$(RM) disks.tmp.zip
	zip -q disks.tmp.zip $(OS_IMGS) $(DEV_IMGS) README.md images/cpm80.png images/mbasic80.png LICENSE*.md tools/pack_floppy_order.py kernel/cpm80.sys kernel/cpmboot.sys
	zip -qj disks.tmp.zip media/diskdefs media/cpm80.cfg media/cpm80
	mv disks.tmp.zip disks.zip

test: test-320
test-320 test-720 test-1440: test-%: media
	./media/cpm80 $*
