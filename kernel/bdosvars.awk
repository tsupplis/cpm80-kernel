# Bind native/CBIOS code to the symbols from this exact relocated BDOS.
# MACLIB (8080) requires CRLF. ASM86 also accepts it.
BEGIN {
    bind["USRCODE"] = "usraddr"
    bind["FUNCTAB"] = "fnbase"
    bind["ENTSP"] = "usrsp"
    bind["CMDRET"] = "ccpret"
    bind["READ"] = "oldread"
    bind["KBCHAR"] = "pendkey"
    bind["COLUMN"] = "doscol"
    bind["LISTCP"] = "listcpy"
}
{
    sub(/\r$/, "")
    for (i = 2; i <= NF; i++) {
        if ($i in bind && (($i == "CMDRET") == (FILENAME == "ccp80.sym"))) {
            if (++seen[$i] != 1 || $(i-1) !~ /^[0-9A-F][0-9A-F][0-9A-F][0-9A-F]$/)
                exit 1
            printf "%s equ 0%sh\r\n", bind[$i], $(i-1)
        }
    }
}
END { for (name in bind) if (seen[name] != 1) exit 1 }
