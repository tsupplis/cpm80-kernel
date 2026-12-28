; Test-only adapter for VOLUME. Forward to the real DF32 interface.
; On a new volume fail the first data write and the highest spare.
; On an existing volume fail one loader, MBR or label write after modifying the disk.
        name    hdfail
        public  testio
        extrn   hdcall,hdchs,hdunit
        cseg
testio: mov     a,c
        cpi     74h
        jnz     io
        mvi     a,1
        sta     checked
        jmp     hdcall
io:     cpi     73h
        jnz     hdcall
        lhld    hdchs
        lda     checked
        ora     a
        jz      surface
        lda     hdunit+1
        ora     a
        jnz     hdcall
        mov     a,h
        ora     a
        jz      mbr
        cpi     1
        jnz     hdcall
        mov     a,l
        cpi     4
        jz      once
        cpi     9
        jnz     hdcall
        jmp     once
mbr:    mov     a,l
        cpi     1
        jnz     hdcall
once:   lda     failed
        ora     a
        jnz     hdcall
        inr     a
        sta     failed
        jmp     fault
surface:
        lda     hdunit+1
        ora     a
        jnz     spare
        mov     a,h
        cpi     2
        jnz     hdcall
        mov     a,l
        cpi     1
        jnz     hdcall
        jmp     fault
spare:  cpi     3
        jnz     hdcall
        mov     a,h
        cpi     10
        jnz     hdcall
        mov     a,l
        cpi     14
        jnz     hdcall
fault:  call    hdcall
        mvi     a,1
        ret
checked: db     0
failed: db      0
        end
