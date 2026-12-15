ASM86 ?= cpm86_asm86
GENCMD ?= cpm86_gencmd

.PHONY: all check clean
.DELETE_ON_ERROR:
all: go80.cmd

go80.h86: go80.a86 Makefile
	$(RM) $@
	$(ASM86) go80
	test -s $@

# Single segment including the private stack at 0800h.
go80.cmd: go80.h86 Makefile
	$(GENCMD) $< 8080 'CODE[M80]'

check: go80.cmd
	cmdinfo $<

clean:
	$(RM) go80.cmd go80.h86 go80.lst go80.sym
