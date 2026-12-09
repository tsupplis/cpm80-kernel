; PL/M-80 passes function in C and argument in DE. BDOS returns a byte in A.
; The COM entry at 0100h jumps to the compiler-generated LXI SP before pstart.
        name    cpmio
        public  mon1,mon2,mon3,maxb,fcb
        extrn   pstart
        cseg
        jmp     pstart-3
mon1    equ     0005h
mon2    equ     0005h
mon3    equ     0005h
maxb    equ     0006h
fcb     equ     005ch
        end
