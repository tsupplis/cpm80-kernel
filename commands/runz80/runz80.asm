; RUNZ80.COM -- launch a Z80 transient in the existing CP/M bank.
; V2 ABI: WBOOT+55 holds Z802 followed by a callable service entry.
; WBOOT+52 is the existing native BIOS gateway. Only use either entry
; after verifying the signature. All foreign-system paths execute 8080.
        org     100h
bdos    equ     5
fcb     equ     5ch
tail    equ     80h
; In this ABI the CCP slot starts at E100h and BDOS at EA00h. Warm boot restores it.
work    equ     0e100h          ; 36-byte program FCB
pump    equ     work+40         ; loader survives replacement of 0100h
start:  lhld    1
        lxi     d,55
        dad     d
        lxi     d,sign
        mvi     b,4
match:  ldax    d
        cmp     m
        jnz     foreign
        inx     d
        inx     h
        dcr     b
        jnz     match
        shld    enter+1
        lxi     d,0fff9h        ; original native gateway, seven bytes back
        dad     d
        shld    query+1
        ; 3Ch returns 0 without interpreter RAM, 1 when available and 2
        ; from inside the interpreter. Check before touching the TPA loader;
        ; a CPU flag test cannot tell this on a uPD9002, whose 8080 mode is a Z80.
        mvi     a,3ch
query:  call    0
        ora     a
        jz      lowram
        dcr     a
        jnz     nested
        ; Use the counted CCP tail; its last byte need not be followed by NUL.
        lda     tail
        mov     e,a
        mvi     d,0
        lxi     h,tail+1
        dad     d
        mvi     m,0             ; at most 0100h; start has already executed
        lxi     h,tail+1
        call    spaces
        mov     a,m
        ora     a
        jz      usage
        lxi     d,work
        mvi     c,0             ; require an exact program name
        call    parse
        jc      usage
        push    h               ; position of guest arguments
        lda     work+1
        cpi     ' '
        jz      usage
        lxi     h,work+1
        mvi     b,11
exact:  mov     a,m
        cpi     '?'
        jz      usage
        inx     h
        dcr     b
        jnz     exact
        lxi     h,work+9
        mov     a,m
        cpi     ' '
        jnz     suffix
        lxi     d,zpm
        call    setext
        call    open
        jnz     opened
        lxi     d,com
        call    setext
        jmp     tryopen
suffix: lxi     d,zpm
        call    same
        jz      tryopen
        lxi     d,com
        call    same
        jnz     usage
tryopen:call    open
        jz      nofile
opened: pop     h
        ; Make the two default FCB headers before shifting the counted tail.
        push    h
        lxi     d,fcb
        call    argument
        lxi     d,fcb+16
        call    argument
        xra     a
        sta     fcb+32
        pop     h
        lxi     d,tail+1
        mvi     b,0
shift:  mov     a,m
        stax    d
        ora     a
        jz      shifted
        inx     h
        inx     d
        inr     b
        jmp     shift
shifted:mov     a,b
        sta     tail
        lxi     h,reader
        lxi     d,pump
        mvi     b,endrd-reader
copy:   mov     a,m
        stax    d
        inx     h
        inx     d
        dcr     b
        jnz     copy
        jmp     pump
; Load 0100h through the byte below the page-aligned work area.
; This code runs at pump, so all internal targets must be relocated.
reader: lxi     sp,0ea00h
        lxi     h,100h
rdloop: push    h
        xchg
        call    pump+readrec-reader
        pop     h
        ora     a
        jnz     pump+eof-reader
        lxi     d,128
        dad     d
        mov     a,h
        cpi     work shr 8
        jc      pump+rdloop-reader
        ; Exactly full: probe for EOF without reading over the FCB or
        ; this loader. Only an oversized file can overwrite the tail,
        ; and in that case we warm boot without entering the guest.
        lxi     d,tail
        call    pump+readrec-reader
        dcr     a
        jz      pump+ready-reader
badload:lxi     d,pump+badmsg-reader
        mvi     c,9
        call    bdos
        jmp     0
eof:    dcr     a
        jnz     pump+badload-reader
        mov     a,h
        cpi     1
        jnz     pump+ready-reader
        mov     a,l
        ora     a
        jz      pump+badload-reader
ready:  lxi     d,tail
        mvi     c,26
        call    bdos
        mvi     a,3dh
enter:  jmp     0               ; the CBIOS warm boots on return
readrec:mvi     c,26            ; DE = DMA address for one record
        call    bdos
        lxi     d,work
        mvi     c,20
        jmp     bdos
badmsg: db      'RUNZ80: bad load.$'
endrd:
; Default arguments use CCP delimiters and truncate each field. Leave
; the counted tail intact for programs that parse their own arguments.
; An invalid drive leaves the header blank. Skip the malformed operand
; so the second FCB cannot pick up a fragment of the first.
argument:
        mvi     c,1
        call    parse
        rnc
skiparg:mov     a,m
        ora     a
        rz
        cpi     ' '
        rz
        inx     h
        jmp     skiparg
; HL scans the operand, DE points at a 16-byte header. C=0 requires
; a complete 8.3 program name. Carry reports a malformed operand.
parse:  push    d
        xra     a
        stax    d
        inx     d
        mvi     b,11
        mvi     a,' '
pad:    stax    d
        inx     d
        dcr     b
        jnz     pad
        xra     a
        mvi     b,4
clear:  stax    d
        inx     d
        dcr     b
        jnz     clear
        pop     d
        call    spaces
        mov     a,m
        ora     a
        rz
        inx     h
        mov     a,m
        dcx     h
        cpi     ':'
        jnz     nodrv
        mov     a,m
        sui     'A'-1
        cpi     1
        rc
        cpi     17
        cmc
        rc
        stax    d
        inx     h
        inx     h
nodrv:  inx     d
        mvi     b,8
        call    field
        rc
        mov     a,m
        cpi     '.'
        jnz     parsed
        inx     h
        mvi     b,3
        call    field
        rc
parsed: mov     a,c
        ora     a
        rnz                     ; leave the CCP delimiter for the next scan
        mov     a,m
        ora     a
        rz
        cpi     ' '
        rz
        stc
        ret
field:  mov     a,m
        ora     a
        jz      advance
        cpi     ' '
        jz      advance
        cpi     '.'
        jz      advance
        mov     a,c
        ora     a
        jz      width
        mov     a,m
        cpi     '='
        jz      advance
        cpi     5fh             ; CCP left arrow
        jz      advance
        cpi     ':'
        jz      advance
        cpi     ';'
        jz      advance
        cpi     '<'
        jz      advance
        cpi     '>'
        jz      advance
width:  mov     a,b
        ora     a
        jnz     store
        mov     a,c
        ora     a
        stc
        rz                      ; reject a truncated executable name
        inx     h               ; discard excess argument bytes up to delimiter
        jmp     field
store:  mov     a,m
        inx     h
        cpi     '*'
        jz      star
        stax    d
        inx     d
        dcr     b
        jmp     field
star:   mvi     a,'?'
stars:  stax    d
        inx     d
        dcr     b
        jnz     stars
        jmp     field
advance:mov     a,b
        ora     a
        rz
        inx     d
        dcr     b
        jmp     advance
spaces: mov     a,m
        cpi     ' '
        rnz
        inx     h
        jmp     spaces
setext: lxi     h,work+9
        mvi     b,3
extcpy: ldax    d
        mov     m,a
        inx     h
        inx     d
        dcr     b
        jnz     extcpy
        ret
same:   lxi     h,work+9
        mvi     b,3
cmpnam: ldax    d
        cmp     m
        rnz
        inx     h
        inx     d
        dcr     b
        jnz     cmpnam
        ret
open:   lxi     h,work+12
        mvi     b,24
        xra     a
zero:   mov     m,a
        inx     h
        dcr     b
        jnz     zero
        lxi     d,work
        mvi     c,15
        call    bdos
        inr     a
        ret
nested: lxi     d,nestmsg
        jmp     report
foreign:lxi     d,wrong
        jmp     report
lowram: lxi     d,ram
        jmp     report
usage:  lxi     d,syntax
        jmp     report
nofile: lxi     d,absent
report: mvi     c,9
        call    bdos
        jmp     0
sign:   db      'Z802'
zpm:    db      'ZPM'
com:    db      'COM'
nestmsg: db     'RUNZ80 cannot be nested.$'
wrong:  db      'RUNZ80 requires CP/M-80 for NEC V20 with Z80 support.$'
ram:    db      'RUNZ80 requires 84 KiB RAM.$'
syntax: db      'Usage: RUNZ80 [d:]program[.ZPM|.COM] [arguments]$'
absent: db      'RUNZ80: program not found.$'
        end
