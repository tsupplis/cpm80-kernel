; Link last. BOTTOM is the first free byte after the stack and data.
; MAXB is the address of BDOS, the exclusive upper limit of the TPA.
; Keep the CCP stack until the entry check succeeds.
        name    cpmio
        public  start,mon1,mon2,mon3,maxb,fcb
        extrn   pstart
; PL/M-80 passes the function in C and the argument in DE.
mon1    equ     0005h
mon2    equ     0005h
mon3    equ     0005h
maxb    equ     0006h
fcb     equ     005ch

        cseg
start:  lhld    maxb
        lxi     d,bottom
        mov     a,e
        sub     l
        mov     a,d
        sbb     h
        jc      pstart-3        ; BOTTOM < MAXB, enter PL/M at LXI SP
        mvi     c,9
        lxi     d,msg
        call    mon1
        jmp     0
msg:    db      'Not enough memory',13,10,'$'

        dseg
bottom  equ     $
        end
