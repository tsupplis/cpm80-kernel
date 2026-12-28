;	Exercise public BDOS directory searches and chain the BIOS disk jumps.
;	The host installs SCAN0..SCAN5 in order, crossing a record boundary.
;	One name carries attribute bits. No access to kernel data is required.
	org	100h
	lxi	d,pattern
	mvi	c,17		; Search First
	call	5
found:	cpi	0ffh
	jz	last
	cpi	4
	jnc	bad
	rrc			; A = slot * 32
	rrc
	rrc
	adi	85h		; 0080h + user byte + 'SCAN'
	mov	l,a
	mvi	h,0
	mov	a,m
	ani	7fh
	lxi	h,want
	cmp	m
	jnz	bad
	inr	m
	lxi	d,pattern
	mvi	c,18		; Search Next
	call	5
	jmp	found
last:	lda	want
	cpi	'6'
	jnz	bad

;	Observe ordinary create, write and close. Undo every hook before
;	returning to the CCP, including when a BDOS call fails.
	call	swap
	lxi	d,fcb! mvi c,22! call 5
	inr	a! jz failed
	lxi	d,fcb! mvi c,21! call 5
	ora	a! jnz failed
	lxi	d,fcb! mvi c,16! call 5
	inr	a! jz failed
	call	swap
	lxi	d,report
	jmp	print
failed:	call	swap
bad:	lxi	d,error
print:	mvi	c,9
	jmp	5

;	WBOOT is the second BIOS jump. SETTRK's operand is 28 bytes later.
;	Exchange each BIOS jump destination with its hook's final JMP.
;	The first exchange chains to the BIOS, the second restores it.
swap:	lhld	1
	lxi	d,28
	dad	d
	lxi	d,trkj+1! call exchange
	lxi	d,secj+1! call exchange
	lxi	d,dmaj+1! call exchange
	lxi	d,rdj+1!  call exchange
	lxi	d,wrj+1!  call exchange
	inx	h! inx h! inx h	; skip LISTST
	lxi	d,xltj+1
exchange:
	ldax	d! mov c,a! mov a,m! stax d! mov m,c
	inx	d! inx h
	ldax	d! mov c,a! mov a,m! stax d! mov m,c
	inx	h! inx h
	ret

trk:	push	psw! mvi a,'1'! sta bits!   pop psw
trkj:	jmp	trk
sec:	push	psw! mvi a,'1'! sta bits+1! pop psw
secj:	jmp	sec
dma:	push	psw! mvi a,'1'! sta bits+2! pop psw
dmaj:	jmp	dma
rd:	push	psw! mvi a,'1'! sta bits+3! pop psw
rdj:	jmp	rd
wr:	push	psw! mvi a,'1'! sta bits+4! pop psw
wrj:	jmp	wr
xlt:	push	psw! mvi a,'1'! sta bits+5! pop psw
xltj:	jmp	xlt

report:	db	'DIRTEST '
bits:	db	'000000$'
error:	db	'DIRTEST FAILED$'
want:	db	'0'
pattern: db	0,'SCAN?   BIN'
	dw	0,0,0,0,0,0,0,0,0,0,0,0
fcb:	db	0,'PROBE   DAT'
	dw	0,0,0,0,0,0,0,0,0,0,0,0
	end
