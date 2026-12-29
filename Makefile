.PHONY: all commands kernel media images dist test clean
all: media

# DFORM owns both boot stages. The kernel consumes them before any tests.
commands:
	$(MAKE) -C commands all
kernel: commands
	$(MAKE) -C kernel all
media: kernel
	$(MAKE) -C media all

clean:
	$(MAKE) -C tests clean
	$(MAKE) -C kernel clean
	$(MAKE) -C commands clean
	$(MAKE) -C media clean
	$(RM) $(OS_IMGS) $(DEV_IMGS) disks.zip disks.tmp.zip edix.zip edix.tmp.zip

SIZES = 320 720 1440
OS_IMGS = $(foreach s,$(SIZES),cpm80-$(s).img)
DEV_IMGS = $(foreach s,$(SIZES),cpm80-$(s)-dev.img)

images: media
	$(MAKE) $(OS_IMGS) $(DEV_IMGS)

$(addprefix media/,$(OS_IMGS) $(DEV_IMGS)): | media
	@test -s $@

$(OS_IMGS) $(DEV_IMGS): %: media/%
	cp $< $@

# Keep the editor kit separate from the boot and development floppies.
# Both programs come from the normal command build. ZIP -k emits DOS names.
EDIX = commands/edix
EDPROFILES = ibmpc.cfg vt52.cfg vt100.cfg ansi.cfg adm3a.cfg h19.cfg tvi925.cfg kaypro.cfg
EDFILES = $(EDPROFILES) readme.txt LICENSE.md
edix.zip: commands $(addprefix $(EDIX)/,$(EDFILES)) Makefile
	$(RM) edix.tmp.zip
	cd $(EDIX) && zip -qk ../../edix.tmp.zip edix.com edconf.com $(EDFILES)
	mv edix.tmp.zip $@

dist: images edix.zip
	$(RM) disks.tmp.zip
	zip -q disks.tmp.zip $(OS_IMGS) $(DEV_IMGS) README.md images/cpm80.png images/mbasic80.png LICENSE*.md tools/pack_floppy_order.py kernel/cpm80.sys kernel/cpmboot.sys
	zip -qj disks.tmp.zip media/diskdefs media/cpm80.cfg media/cpm80
	mv disks.tmp.zip disks.zip

# Tests may write only to their own scratch directories. Include the
# reusable kernel disks in the snapshot so a guest cannot modify them.
SNAPSHOT = find commands kernel -type f ! -path 'commands/*/tests/*' \
    ! -path 'kernel/tests/work/tmp/*' \
    \( -name '*.cmd' -o -name '*.com' -o -name '*.hlp' -o -name '*.bin' \
    -o -name '*.sys' -o -name '*.img' -o -name '*.raw' -o -name '*.cfg' \) \
    -exec cksum {} + | LC_ALL=C sort

test: kernel
	@set -e; for file in Makefile $$(find commands kernel media tests -name Makefile ! -path '*/tests/work/*' ! -path 'tests/work/*'); do \
		grep -Eq '^\.PHONY:.*[[:space:]]test([[:space:]]|$$)' "$$file" && \
		test "$$(grep -c '^test:' "$$file")" -eq 1 && \
		! grep -Eq '^(check([-: ]|$$)|test-)' "$$file" || \
		{ echo "$$file: expected one phony test target"; exit 1; }; \
	done
	@bad=$$(find commands kernel media tests tools \( -path '*/tests/work' -o -path 'tests/work' \) -prune -o \
		\( -type d -name test -o -name '*.py' ! -path 'tools/pack_*.py' ! -name 'test_*.py' \
		-o -name 'test_*.py' ! -path '*/tests/*' ! -path 'tests/*' \) -print); \
	test -z "$$bad" || { echo "Use tests/ and prefix Python tests with test_"; echo "$$bad"; exit 1; }
	@if grep -nE 'cpm80-.*\.img|media/[^ ]*\.img|\$$\(MAKE\).* -C \.\.' \
	    commands/Makefile commands/*/Makefile commands/*/tests/Makefile kernel/Makefile \
	    kernel/tests/Makefile tests/Makefile tests/test_*.py commands/*/tests/test_*.py kernel/tests/test_*.py; then \
		echo "Kernel and command tests must use private disks and prebuilt sibling inputs"; exit 1; \
	fi
	@set -e; trap '$(MAKE) -C tests clean || exit 1' EXIT; \
	before=$$($(SNAPSHOT)); result=0; \
	$(MAKE) -C kernel test && $(MAKE) -C commands test && \
	$(MAKE) -C tests all && $(MAKE) -C tests test || result=$$?; \
	after=$$($(SNAPSHOT)); \
	if test "$$before" != "$$after"; then \
		echo "Tests changed a build output or private disk"; \
		mkdir -p tests/work; printf '%s\n' "$$before" > tests/work/before; \
		printf '%s\n' "$$after" | diff tests/work/before -; exit 1; \
	fi; exit $$result
	@for dir in commands/*/tests/work kernel/tests/work/tmp tests/work; do \
		test ! -d "$$dir" || { echo "Test left scratch directory $$dir"; exit 1; }; \
	done
