SUBDIRS=asm ddt dump ed load pip stat submit xsub movcpm sysgen dform

all check clean:
	set -e; for d in $(SUBDIRS); do $(MAKE) -C $$d $@; done

.PHONY: all check clean
