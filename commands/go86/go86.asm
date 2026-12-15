; GO86.COM -- request single-user CP/M-86 on the next BIOS warm boot.
; Only the native CP/M-80 BIOS owns the reset. Never execute CALLN
; directly in a foreign 8080 environment.
        org     100h
bdos    equ     5
dma     equ     80h
start:  lxi     sp,stack
        mvi     c,12
        call    bdos
        mov     a,h
        ora     a
        jnz     foreign
        mov     a,l
        cpi     22h
        jnz     foreign
        lhld    1
        lxi     d,48            ; WBOOT+48: DF32 then JMP to CALLN 82h
        dad     d
        lxi     d,sign
        mvi     b,4
        call    match
        jnz     foreign
        shld    gate+1
        lxi     d,3
        dad     d
        lxi     d,zsign
        mvi     b,4
        call    match
        jnz     foreign
        lxi     d,0             ; older BIOSes and RUNZ80 return 1
        call    native
        cpi     86h
        jnz     foreign

        mvi     e,0ffh
        mvi     c,32
        call    bdos
        sta     olduser
        mvi     e,0
        mvi     c,32
        call    bdos
        lxi     h,kernel
        call    open
        lxi     d,missing
        jz      restore
        call    check
        lxi     d,badfile
        jnz     restore
        lxi     h,selector
        call    open
        jz      oldboot
        call    check
        jnz     oldboot
        lxi     d,3836h
        call    native
        ora     a
        jnz     driveerr
        db      0edh,0fdh       ; RETEM completes the kernel's BRKEM
driveerr:lxi    d,baddrv
        jmp     restore
oldboot:lxi     d,badboot
restore:push    d
        lda     olduser
        mov     e,a
        mvi     c,32
        call    bdos
        pop     d
        jmp     error
foreign:lxi     d,badhost
error:  mvi     c,9
        call    bdos
        jmp     0

native: lxi     b,474fh
        mvi     a,3bh
gate:   jmp     0

match:  ldax    d
        cmp     m
        rnz
        inx     d
        inx     h
        dcr     b
        jnz     match
        ret

; Drive zero means the current drive. Both FCBs are read-only.
open:   shld    current
        xchg
        mvi     c,15
        call    bdos
        inr     a
        ret
read:   lhld    current
        xchg
        mvi     c,20
        call    bdos
        ora     a
        ret

; Require one absolute CODE group at 0051h, covering the entry at
; 2500h. Read the declared paragraphs and require EOF immediately after.
check:  call    read
        rnz
        lda     dma
        cpi     1
        rnz
        lhld    dma+3
        mov     a,l
        cpi     51h
        rnz
        lda     dma+9
        ora     h
        rnz
        lhld    dma+1
        mov     a,h
        cpi     0ah
        jnc     invalid
        cpi     2
        jc      invalid
        jnz     sizeok
        mov     a,l
        cpi     54h             ; include the whole BIOS jump table
        jc      invalid
sizeok: shld    left
        mvi     a,74            ; 2500h / 128 records
        sta     index
next:   call    read
        rnz
        lda     index
        ora     a
        jnz     advance
        call    entry
        rnz
        xra     a
advance:dcr     a
        sta     index
        lhld    left
        mov     a,l
        sui     8
        mov     l,a
        mov     a,h
        sbi     0
        mov     h,a
        jc      eof
        shld    left
        ora     l
        jnz     next
eof:    call    read
        cpi     1
        ret
invalid:mvi     a,1
        ora     a
        ret

; The PC CP/M-86 BIOS begins with 21 near JMPs. The selector has
; a short JMP followed by the extended GO86 version tag.
entry:  lhld    current
        lxi     d,kernel
        mov     a,h
        cmp     d
        jnz     tag
        mov     a,l
        cmp     e
        jnz     tag
        lxi     h,dma
        lxi     d,3
        mvi     b,21
jumps:  mov     a,m
        cpi     0e9h
        rnz
        dad     d
        dcr     b
        jnz     jumps
        ret
tag:    lxi     h,dma+2
        lxi     d,version
        mvi     b,12
        jmp     match

sign:   db      'DF32'
zsign:  db      'Z802'
version:db      'CPMBOOT1GO86'
badhost:db      'GO86 requires CP/M-80 with warm restart support.$'
missing:db      'CPM86.SYS not found on current drive in user 0.$'
badfile:db      'Invalid or incomplete CPM86.SYS.$'
badboot:db      'Install the GO86 selector as CPM.SYS in user 0.$'
baddrv: db      'GO86 requires a bootable physical drive.$'
kernel: db      0,'CPM86   SYS'
        db      0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
selector: db    0,'CPM     SYS'
        db      0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
current:ds      2
left:   ds      2
index:  ds      1
olduser:ds      1
        ds      128
stack   equ     $
        end
