.PHONY: all check clean kernel commands
all: kernel commands
kernel commands:
	$(MAKE) -C $@ all
check: all
	$(MAKE) -C kernel check
	$(MAKE) -C commands check
clean:
	$(MAKE) -C kernel clean
	$(MAKE) -C commands clean
