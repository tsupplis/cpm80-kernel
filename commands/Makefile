SUBDIRS=asm80 cls ddt80 dump ed edix help80 hexcom load pip stat submit xsub movcpm sysgen dform hdmaint ver80 runz80 more go80 go86

all check clean:
	set -e; for d in $(SUBDIRS); do $(MAKE) -C $$d $@; done

.PHONY: all check clean
