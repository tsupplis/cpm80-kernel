; Swap A: at the prompt. Block 23 is occupied only on the replacement.
; Check the login bit and allocation map before a full reset can hide a miss.
	org	100h
	call	state
	cpi	1
	jnz	bad
	lxi	d,prompt
	mvi	c,9
	call	5
	mvi	c,1
	call	5
	sta	mode
	lxi	d,1
	mvi	c,37
	call	5
	mvi	c,24
	call	5
	ani	1
	jnz	bad
	lda	mode
	cpi	'1'
	jnz	byfile
	mvi	e,0
	mvi	c,14
	call	5
	jmp	check
byfile:	lxi	d,fcb
	mvi	c,15
	cpi	'2'
	jz	access
	mvi	a,1
	stax	d
	lda	mode
	cpi	'3'
	jz	access
	mvi	a,'?'
	stax	d
	mvi	c,17
access:	call	5
	inr	a
	jz	bad
check:	call	state
	cpi	3
	jnz	bad
	mvi	c,13
	call	5
	call	state
	cpi	3
	jnz	bad
	lxi	d,passed
	jmp	print
bad:	lxi	d,failed
print:	mvi	c,9
	call	5
	jmp	0
; Return bit 0 for A: logged in and bit 1 for block 23 allocated.
state:	mvi	c,27
	call	5
	inx	h
	inx	h
	mov	a,m
	ani	1
	add	a
	push	psw
	mvi	c,24
	call	5
	ani	1
	mov	b,a
	pop	psw
	ora	b
	ret
mode:	db	0
prompt:	db	'SWAP>','$'
passed:	db	13,10,'RELOGIN OK','$'
failed:	db	13,10,'RELOGIN FAILED','$'
fcb:	db	0,'CPM     SYS',0,0,0,0
	ds	20
	end
