; VER80 -- report the running CP/M BDOS version (function 12).
; Adapted from asm-util/ver80.mac for Digital Research ASM.

        org     100h
bdos    equ     5
        mvi     c,12
        call    bdos
        call    conv
        lxi     d,osname
        mvi     c,9
        call    bdos
        jmp     0

; The major version is the high nibble, the minor version the low nibble.
; Convert each to an ASCII hex digit in the printable version string.
conv:   push    psw
        rrc
        rrc
        rrc
        rrc
        call    digit
        sta     number
        pop     psw
        call    digit
        sta     number+2
        ret

digit:  ani     0fh
        cpi     10
        jc      decimal
        adi     7
decimal: adi    '0'
        ret

osname: db      'CP/M BDOS '
number: db      '0.0',13,10,'$'
        end
