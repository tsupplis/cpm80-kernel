; Exercise the BIOS terminal directly, bypassing BDOS character translation.
; KEYIN keeps the final screen stable so the test can inspect VGA attributes.
	org	100h
	lhld	1
	lxi	d,9	; WBOOT+9 is CONOUT
	dad	d
	shld	putch+1
	; Hide the status row, change user through BDOS, then show it again.
	; The CCP was in user zero when it started this transient.
	mvi c,2! mvi e,27! call 5
	mvi c,2! mvi e,'0'! call 5
	mvi c,32! mvi e,17! call 5
	mvi c,2! mvi e,27! call 5
	mvi c,2! mvi e,'1'! call 5
	lxi	h,stream
outloop:mov	a,m
	ora	a
	jz	hold
	mov	c,a
	inx	h
	push	h
putch:	call	0
	pop	h
	jmp	outloop
hold:	mvi	c,1
	call	5
	lxi	d,finish
	mvi	c,9
	call	5
	jmp	0
finish:	db	27,'EVT52 DONE',13,10,'$'
stream:	db	27,'E'
	rept	26
	db	'scroll',13,10
	endm
	db	27,'Y%*',27,'rX',27,'j'
	db	27,'Y! Z',27,'k',27,'q',27,'uY'
	db	27,'Y7o',27,'wPQ',27,'v',27,'HVT52 READY',0
	end
