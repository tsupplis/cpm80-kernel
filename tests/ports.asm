; Verify BIOS LISTST and echo four binary bytes via BDOS 3 and 4.
	org	100h
	lhld	1	; WBOOT to LISTST, fourteen jump slots
	lxi	d,42
	dad	d
	shld	poll+1
poll:	call	0
	ora	a
	jz	off
	cpi	0ffh
	jnz	bad
	lxi	d,ready
	mvi	c,9
	call	5
	mvi	b,4
again:	push	b
	mvi	c,3
	call	5
	mov	e,a
	mvi	c,4
	call	5
	pop	b
	dcr	b
	jnz	again
	jmp	0
off:	lxi	d,absent
	jmp	print
bad:	lxi	d,invalid
print:	mvi	c,9
	call	5
	jmp	0
ready:	db	'LPT ready, serial echo>','$'
absent:	db	'LPT offline','$'
invalid: db	'Bad LISTST','$'
	end
