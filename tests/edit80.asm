; Check the BDOS function 10 calling convention from a transient. The PCE
; driver types a, Ctrl-C, b, Return. The guard follows the caller's data.
	org	100h
	lxi	d,prompt
	mvi	c,9
	call	5
	lxi	d,buffer
	mvi	c,10
	call	5
	lxi	h,buffer+1
	lxi	d,expect
	mvi	b,6
check:	ldax	d
	cmp	m
	jnz	failed
	inx	d
	inx	h
	dcr	b
	jnz	check
	lxi	d,success
	mvi	c,9
	call	5
	; Return normally to the CCP. The next Ctrl-C must pass through
	; the warm-boot vector. Report the visit and chain to the CBIOS.
	lhld	1
	shld	chain+1
	lxi	d,9	; WBOOT + 9 = CONOUT
	dad	d
	shld	putch+1
	lxi	h,onwarm
	shld	1
	ret
onwarm:	lxi	h,wboot	; function 10 is still active, use BIOS output
show:	mov	a,m
	ora	a
	jz	chain
	mov	c,a
	inx	h
	push	h
putch:	call	0
	pop	h
	jmp	show
chain:	jmp	0
failed:	lxi	d,error
	mvi	c,9
	call	5
	jmp	0
prompt:	db	27,'w','APP INPUT>','$'
buffer:	db	4,0,0,0,0,0,0a5h
expect:	db	3,'a',3,'b',0,0a5h
success: db	13,10,'APP INPUT OK','$'
wboot:	db	13,10,'WBOOT VECTOR OK',27,'v',0
error:	db	13,10,'APP INPUT FAILED','$'
	end
