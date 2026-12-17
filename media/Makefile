SIZES = 320 720 1440
OS_IMGS = $(foreach s,$(SIZES),cpm80-$(s).img)
DEV_IMGS = $(foreach s,$(SIZES),cpm80-$(s)-dev.img)
OS_CMDS = asm80 cls ddt80 dump ed edix help80 hexcom load pip stat submit xsub dform hdmaint ver80 runz80 more go86
OS_FILES = $(foreach c,$(OS_CMDS),../commands/$(c)/$(c).com) ../commands/help80/help80.hlp ../commands/go80/go80.cmd
DEV_CMDS = asm80 ed hexcom pip submit
DEV_FILES = ../kernel/cpmboot.sys $(wildcard ../dev/*.com ../dev/*.rel) ../dev/bcload $(foreach c,$(DEV_CMDS),../commands/$(c)/$(c).com)
MEDIA_SRC = Makefile diskdefs ../tools/pack_media.py ../tools/pack_floppy_320.py ../tools/pack_floppy_order.py ../commands/dform/bootsect.bin ../commands/dform/loader.bin
MKMEDIA = python3 -B ../tools/pack_media.py --boot ../commands/dform/bootsect.bin --loader ../commands/dform/loader.bin


.PHONY: all clean
all: $(OS_IMGS) $(DEV_IMGS)

$(OS_IMGS): cpm80-%.img: ../kernel/cpm80.sys ../kernel/cpmboot.sys $(OS_FILES) $(MEDIA_SRC)
	$(MKMEDIA) --size $* --system ../kernel/cpm80.sys $@ ../kernel/cpmboot.sys $(OS_FILES)

$(DEV_IMGS): cpm80-%-dev.img: $(DEV_FILES) $(MEDIA_SRC)
	$(MKMEDIA) --size $* $@ $(DEV_FILES)

clean:
	$(RM) $(OS_IMGS) $(DEV_IMGS)
