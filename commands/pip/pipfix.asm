; DRI CP/M 2.2 PIP patches, 21 January 1982.
; Absolute addresses refer to the unpadded published PL/M program.

; 05: use the object-transfer flag throughout file-to-file copying.
        org     0713h
        lda     1e04h
        lxi     h,1f5eh

; 06: PRN uses the existing IOBYTE assignment.
        org     0c69h
        nop
        nop

        org     1099h
        lda     1f5eh

; 04: reset the previous match length when enabling the quit string.
        org     1168h
        lxi     h,1f62h
        mov     a,m
        sta     1df7h
        mvi     m,0
        lxi     h,1df9h
        mov     a,m
        mvi     m,0
        inr     a
        dcx     h
        mov     m,a

        org     1640h
        lda     1f5eh
        end
