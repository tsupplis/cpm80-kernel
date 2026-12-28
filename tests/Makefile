# Cross-component tests. The root has already built commands and kernels.
KERNEL ?= ../kernel
COMMANDS ?= ../commands
MAC ?= ../dev/mac80.com
PYTHON ?= python3
export TEST_KERNEL = $(abspath $(KERNEL))
export TEST_COMMANDS = $(abspath $(COMMANDS))
export TMPDIR = $(CURDIR)/work
export PYTHONOPTIMIZE = 0

PROBES = edit80 field80 status80 echo80 relogin dirtest ports video
SYSTEMS = $(KERNEL)/cpm80.sys $(KERNEL)/cpmboot.sys ref/cpm.sys ref/ccpm.sys
PRIVATE = $(KERNEL)/tests/work/os.img $(KERNEL)/tests/work/blank.raw $(KERNEL)/tests/work/pce.cfg
PROGRAMS = $(foreach c,asm80 hexcom pip runz80 submit ver80 go86,$(COMMANDS)/$(c)/$(c).com) \
           $(COMMANDS)/go80/go80.cmd

.PHONY: all test clean
all: $(addprefix work/,$(addsuffix .com,$(PROBES))) work/video.hex

work/video.asm: vt52.asm
	mkdir -p work
	cp $< $@

work/%.asm: %.asm
	mkdir -p work
	cp $< $@

work/%.hex: work/%.asm $(MAC)
	cd work && tnylpo -n $(abspath $(MAC)) $*
	test -s $@

# The guest HEXCOM writes whole records. Use the unpadded host program
# to check the meaningful bytes and verify record rounding separately.
work/video.com: export HEXCOM_NO_PAD = 1
work/%.com: work/%.hex
	cd work && pcdev_hexcom $*
	test -s $@

BOOTS = code record extent data 8088 directccpm direct80 direct86 only86 only80 \
        select86 timeout86 select80 empty onlyccpm priority selectccpm timeoutccpm select80ccpm
GO80 = hard floppy standalone missing quiet user short renamed signature 8088 concurrent
GO86 = switch concurrent attributes drive cpm86 runz80 missing user short renamed standalone

test: all $(SYSTEMS) $(PRIVATE) $(PROGRAMS) test_cpmboot.py test_ports.py test_go80.py test_go86.py
	@set -e; for case in echo relogin directory errors copy build tail batch profile; do \
		echo "Testing $$case"; $(PYTHON) -B test_cpmboot.py --case $$case; \
	done
	@set -e; for case in $(BOOTS); do \
		echo "Boot $$case"; $(PYTHON) -B test_cpmboot.py --boot $$case; \
	done
	$(PYTHON) -B test_ports.py
	@set -e; for case in $(GO80); do \
		echo "GO80 $$case"; $(PYTHON) -B test_go80.py $$case; \
	done
	@set -e; for case in $(GO86); do \
		echo "GO86 $$case"; $(PYTHON) -B test_go86.py $$case; \
	done

clean:
	$(RM) -r work
