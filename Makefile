.PHONY: all check clean kernel commands
all: kernel commands
# DFORM embeds the two boot stages produced by the kernel build.
commands: kernel
kernel commands:
	$(MAKE) -C $@ all
check: all
	$(MAKE) -C kernel check
	$(MAKE) -C commands check
clean:
	$(MAKE) -C kernel clean
	$(MAKE) -C commands clean
