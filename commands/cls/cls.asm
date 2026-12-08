        org     100h
        lxi     d,clear
        mvi     c,9             ; BDOS console string output
        jmp     5               ; return directly to the CCP
clear:  db      1bh,'E','$'
        end
