; Z80-only instructions and the base page passed by RUNZ80.
; Invocation: RUNZ80 A:TEST A:ONE.TXT B:TWO.BIN
        org     100h
        db      0ddh,21h        ; LD IX,005Ch
        dw      005ch
        db      0ddh,7eh,0      ; LD A,(IX+0)
        cpi     1
        jnz     failed
        lxi     h,005ch
        lxi     d,first
        mvi     b,12
        call    compare
        lxi     h,006ch
        lxi     d,second
        mvi     b,12
        call    compare
        lxi     h,0080h
        lxi     d,args
        mvi     b,argsend-args
        call    compare
        ; BDOS and direct BIOS calls must both see the same guest bank.
        lhld    1
        lxi     d,9             ; BIOS CONOUT = WBOOT + 9
        dad     d
        shld    conout+1
        mvi     c,'Z'
conout: call    0
        lxi     d,ok
        mvi     c,9
        call    5
        ; Turbo Pascal uses the six bytes below the public BDOS entry.
        ; The next CCP lookup must work after this transient returns.
        lhld    6
        mvi     b,6
serial: dcx     h
        mvi     m,0a5h
        dcr     b
        jnz     serial
        ret                     ; exercise the supplied initial stack
compare:ldax    d
        cmp     m
        jnz     failed
        inx     d
        inx     h
        dcr     b
        jnz     compare
        ret
failed: lxi     d,error
        mvi     c,9
        call    5
        jmp     0
first:  db      1,'ONE     TXT'
second: db      2,'TWO     BIN'
args:   db      argsend-args-1,' A:ONE.TXT B:TWO.BIN'
argsend:
ok:     db      '80 base page OK$'
error:  db      'FAILED base page$'
        end
