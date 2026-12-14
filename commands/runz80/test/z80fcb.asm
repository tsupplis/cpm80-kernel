; Print both default FCB names and the counted tail. The vertical bars
; make padding and an empty second operand visible to the host test.
        org     100h
        lxi     d,5dh
        call    name
        lxi     d,6dh
        call    name
        lda     80h
        mov     l,a
        mvi     h,0
        lxi     d,81h
        dad     d
        mvi     m,'$'
        mvi     c,9
        call    5
        jmp     0
name:   lxi     h,11
        dad     d
        mvi     m,'|'
        inx     h
        mvi     m,'$'
        mvi     c,9
        jmp     5
        end
