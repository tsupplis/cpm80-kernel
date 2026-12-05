TOOLS=hexcom hexpat

.PHONY: all clean
.DELETE_ON_ERROR:
all: $(TOOLS)

# The archived sources use K&R C.
%: %.c Makefile
	$(CC) $(CPPFLAGS) $(CFLAGS) -std=gnu89 -o $@ $< $(LDFLAGS)

clean:
	$(RM) $(TOOLS)
