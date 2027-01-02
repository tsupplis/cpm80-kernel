KERNEL ?= ../../../kernel/tests/work
export TEST_DISKS = $(abspath $(KERNEL))
ASM80 ?= ../../asm80/asm80.com
PYTHON ?= python3
export TMPDIR = $(CURDIR)/work
export PYTHONOPTIMIZE = 0

.PHONY: all test clean
all: work/z80args.com work/z80fcb.com

work/%.com: %.asm $(ASM80) Makefile
	mkdir -p work
	cp $< work/
	cd work && tnylpo -n $(abspath $(ASM80)) $*
	cd work && pcdev_hexcom $*

test: all ../runz80.com ../../pip/pip.com ../../ver80/ver80.com \
      $(KERNEL)/os.img $(KERNEL)/pce.cfg test_runz80.py ../../../tests/test_cpmboot.py
	$(PYTHON) -B test_runz80.py --ram 84
	$(PYTHON) -B test_runz80.py --ram 85
	$(PYTHON) -B test_runz80.py --ram 640

clean:
	$(RM) -r work
