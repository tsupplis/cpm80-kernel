.PHONY: all check clean kernel commands tools
all: kernel commands
tools:
	$(MAKE) -C tools all
kernel commands: tools
	$(MAKE) -C $@ all
check: all
	$(MAKE) -C kernel check
	$(MAKE) -C commands check
clean:
	$(MAKE) -C kernel clean
	$(MAKE) -C commands clean
	$(MAKE) -C tools clean
