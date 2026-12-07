; PL/M-80 passes function in C and argument in DE. BDOS returns a byte in A.
        name    cpmio
        public  mon1,mon2,maxb,fcb
mon1    equ     0005h
mon2    equ     0005h
maxb    equ     0006h
fcb     equ     005ch
        end
