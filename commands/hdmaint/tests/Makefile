KERNEL ?= ../../../kernel
export TEST_DISKS = $(abspath $(KERNEL)/tests/work)
MEDIA ?= ../../../media
TOOLS ?= ../../../tools
PYTHON ?= python3
ISIS ?= isis
export PYTHONPATH = $(abspath ../../../tests)
export TMPDIR = $(CURDIR)/work
export PYTHONOPTIMIZE = 0
CASES = refresh cylinder_zero adjacent surface guarded failure_cases \
        small medium large mixed second_drive label_checks cached_drive

.PHONY: all test clean
all: work/boot.img work/hdcheck.com work/fault.com

work/boot.img: $(KERNEL)/tests/work/os.img $(KERNEL)/cpmboot.sys \
               ../hdmaint.com ../../pip/pip.com $(MEDIA)/diskdefs $(TOOLS)/pack_floppy_order.py
	mkdir -p work
	$(PYTHON) -B $(TOOLS)/pack_floppy_order.py untwist $< work/boot.raw
	cd $(MEDIA) && cpmcp -T raw -f cpm86-320 $(CURDIR)/work/boot.raw \
	    $(abspath $(filter %.com %.sys,$^)) 0:
	$(PYTHON) -B $(TOOLS)/pack_floppy_order.py twist work/boot.raw $@

work/hdcheck.com: hdcheck.asm ../../../dev/mac80.com
	mkdir -p work
	cp $< work/
	cd work && tnylpo -n $(abspath ../../../dev/mac80.com) hdcheck
	cd work && pcdev_hexcom hdcheck

# Only this isolated build redirects VOLUME calls to the fault adapter.
work/fault.com: ../Makefile ../volume.plm hdfail.asm ../hdmain.obj ../part.obj ../hdio.obj ../hdboot.obj
	mkdir -p work
	cp $(filter-out %.plm,$^) work/
	grep -F 'hdcall: procedure' ../volume.plm
	sed 's/hdcall/testio/g' ../volume.plm > work/volume.plm
	$(MAKE) -C work volume.obj hdfail.obj
	cd work && $(ISIS) :F3:link 'hdmain.obj,part.obj,volume.obj,hdfail.obj,hdio.obj,hdboot.obj,:F3:plm80.lib' to fault.mod
	cd work && $(ISIS) :F3:locate fault.mod to fault.abs 'code(0100h)' 'stacksize(512)'
	cd work && $(ISIS) :F3:objhex fault.abs to fault.hex
	cd work && pcdev_hexcom fault

test: all test_hdmaint.py ../../../tests/test_cpmboot.py \
      $(KERNEL)/tests/work/pce.cfg $(KERNEL)/tests/work/blank.raw ../../../tests/ref/cpm.sys
	mkdir -p work/isolated
	cp ../Makefile ../hdmain.plm ../part.plm ../volume.plm ../hdio.asm \
	    ../mbr.a86 ../bootsect.a86 ../loader.a86 work/isolated/
	$(MAKE) -C work/isolated all
	cmp ../hdmaint.com work/isolated/hdmaint.com
	$(PYTHON) -B test_hdmaint.py payload
	@set -e; for case in $(CASES); do \
		echo "HDMAINT $$case"; $(PYTHON) -B test_hdmaint.py $$case; \
	done

clean:
	$(RM) -r work
