; TNYLPO runs this fixture on a private copy. The test places the COM
; after the initial JMP and supplies LIMIT and TARGET at 8000h.
; Forward BDOS calls at the reduced TPA limit to the real BDOS.
        name    limit
        org     100h
        jmp     setup
        org     8000h
limit:  dw      0
target: dw      0
setup:  lhld    6
        xchg
        lhld    limit
        shld    6
        mvi     m,0c3h
        inx     h
        mov     m,e
        inx     h
        mov     m,d
        lhld    target
        pchl
        end
