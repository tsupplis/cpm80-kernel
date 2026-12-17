; DRI CP/M 2.2 PIP patches, 21 January 1982.
; Absolute addresses refer to the unpadded PL/M program with scratch protection.

; 05: use the object-transfer flag throughout file-to-file copying.
        org     0742h
        lda     1ec3h
        lxi     h,201dh

; 06: PRN uses the existing IOBYTE assignment.
        org     0cb9h
        nop
        nop

        org     1109h
        lda     201dh

; 04: reset the previous match length when enabling the quit string.
        org     11d8h
        lxi     h,2021h
        mov     a,m
        sta     1eb6h
        mvi     m,0
        lxi     h,1eb8h
        mov     a,m
        mvi     m,0
        inr     a
        dcx     h
        mov     m,a

        org     16b0h
        lda     201dh
        end
