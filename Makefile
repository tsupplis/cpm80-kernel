.PHONY: all check clean kernel commands
all: kernel commands
# DFORM embeds the two boot stages produced by the kernel build.
commands: kernel
kernel commands:
	$(MAKE) -C $@ all
check: all
	$(MAKE) -C kernel check
	$(MAKE) -C commands check
	python3 commands/help80/test/help80.py $(OS_CMDS) dir era ren save type user mac80 rmac80 link80 lib80 sid80
clean:
	$(MAKE) -C kernel clean
	$(MAKE) -C commands clean
	$(RM) $(OS_IMGS) $(DEV_IMGS) disks.zip disks.tmp.zip

# Distribution sizes mirror the CP/M-86 release. The OS defaults to direct
# CP/M-80 boot. Only this project's kernels and commands are packaged.
SIZES = 320 720 1440
OS_IMGS = $(foreach s,$(SIZES),cpm80-$(s).img)
DEV_IMGS = $(foreach s,$(SIZES),cpm80-$(s)-dev.img)
OS_CMDS = asm80 ddt80 dump ed edix help80 hexcom load pip stat submit xsub dform ver80 runz80
OS_FILES = $(foreach c,$(OS_CMDS),commands/$(c)/$(c).com) commands/help80/help80.hlp
DEV_CMDS = asm80 ed hexcom pip submit
DEV_FILES = kernel/cpmboot.sys $(wildcard dev/*.com dev/*.rel) $(foreach c,$(DEV_CMDS),commands/$(c)/$(c).com)
MEDIA_SRC = Makefile diskdefs tools/pack_media.py tools/pack_floppy_320.py tools/pack_floppy_order.py kernel/boot.bin kernel/loader.bin
MKMEDIA = python3 -B tools/pack_media.py --boot kernel/boot.bin --loader kernel/loader.bin

.PHONY: images dist test test-320 test-720 test-1440
images: all
	$(MAKE) -C kernel cpmboot.sys
	$(MAKE) $(OS_IMGS) $(DEV_IMGS)

$(OS_IMGS): cpm80-%.img: kernel/cpm80.sys kernel/cpmboot.sys $(OS_FILES) $(MEDIA_SRC)
	$(MKMEDIA) --size $* --system kernel/cpm80.sys $@ kernel/cpmboot.sys $(OS_FILES)

$(DEV_IMGS): cpm80-%-dev.img: $(DEV_FILES) $(MEDIA_SRC)
	$(MKMEDIA) --size $* $@ $(DEV_FILES)

dist: images
	$(RM) disks.tmp.zip
	zip -q disks.tmp.zip $(OS_IMGS) $(DEV_IMGS) README.md images/cpm80.png images/mbasic80.png LICENSE*.md diskdefs cpm80.cfg cpm80 tools/pack_floppy_order.py kernel/cpm80.sys kernel/cpmboot.sys
	mv disks.tmp.zip disks.zip

test: test-320
test-320 test-720 test-1440: test-%: images
	./cpm80 $*
