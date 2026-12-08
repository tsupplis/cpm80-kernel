TOOLS=cls.com
TNYLPO=tnylpo
ASM80 ?= cpm_asm80
HEXCOM=pcdev_hexcom

.PHONY: all check clean
.DELETE_ON_ERROR:
all: $(TOOLS)

cls.hex: cls.asm Makefile
	$(RM) $@
	$(ASM80) cls
	test -s $@
	! LC_ALL=C grep -aEq '^[A-Z?][[:space:]0-9A-F]' cls.prn

cls.com: cls.hex
	HEXCOM_NO_PAD=1 $(HEXCOM) cls

check: all
	printf '\033E' > cls.exp
	$(TNYLPO) -b cls.com > cls.out
	cmp cls.exp cls.out
	$(RM) cls.exp cls.out

clean:
	$(RM) $(TOOLS) cls.hex cls.prn cls.exp cls.out
