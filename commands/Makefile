SUBDIRS=asm80 cls ddt80 dump ed edix help80 hexcom load pip stat submit xsub movcpm sysgen dform hdmaint ver80 runz80 more go80 go86

.PHONY: all test clean
all clean:
	set -e; for d in $(SUBDIRS); do $(MAKE) -C $$d $@; done

SUITES = $(addsuffix /tests,$(SUBDIRS))
.PHONY: $(SUITES)
test: $(SUITES)
$(SUITES):
	@echo "Testing commands/$(@D)"
	$(MAKE) -C $(@D) test
	@echo "Passed commands/$(@D)"
