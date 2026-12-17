; PL/M-80 passes operation in C, guest buffer in DE. Check the same
; WBOOT-relative DF32 signature as DFORM before probing service 70h.
        name    hdio
        public  mon1,mon2,hdinit,hdcall,hdunit,hdchs
mon1    equ     5
mon2    equ     5
        cseg
hdinit: lhld    1
        lxi     d,48
        dad     d
        lxi     d,magic
        mvi     b,4
match:  ldax    d
        cmp     m
        jnz     absent
        inx     h
        inx     d
        dcr     b
        jnz     match
        shld    gate+1
        mvi     a,70h
        jmp     gate
absent: xra     a
        ret
magic:  db      'DF32'

; BIOS uses BC for ROM CX, DE for ROM DX, HL for the sector buffer.
hdcall: mov     a,c
        lhld    hdchs
        mov     b,h
        mov     c,l
        push    d
        lhld    hdunit
        xchg
        pop     h
gate:   jmp     0
        dseg
hdunit: ds      2
hdchs:  ds      2
        end
