; Keep the first PL/M DATA byte at COM offset 3.
        name    entry
        extrn   start
        cseg
        jmp     start
        end
