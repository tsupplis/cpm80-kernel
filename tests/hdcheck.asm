; Probe DF32 validation without reselecting C between physical reads.
; The disposable disk has a marker at track 8, record 0 on each unit.
	org	100h
	lhld	1
	lxi	d,24		; WBOOT to SELDSK
	dad	d
	shld	select+1
	lxi	d,28		; SELDSK to the DF32 jump
	dad	d
	shld	gate+1
	lxi	b,2
	lxi	d,0
select:	call	0
	mov	a,h
	ora	l
	jz	bad
	lxi	b,8
	mvi	a,10
	call	gate
	lxi	b,0
	mvi	a,11
	call	gate
	lxi	b,80h
	mvi	a,12
	call	gate
	call	readc
	mvi	e,81h
	call	check
	jnz	bad
	call	readc
	lxi	d,prompt
	mvi	c,9
	call	5
	mvi	c,1
	call	5
	; The harness has now damaged both on-disk labels.
	mvi	e,81h
	call	check
	jz	bad
	call	readc
	mvi	e,80h
	call	check
	jz	bad
	call	readc
	lxi	d,passed
	jmp	print
check:	mvi	a,74h
	call	gate
	ora	a
	ret
readc:	xra	a
	sta	80h
	mvi	a,13
	call	gate
	ora	a
	jnz	bad
	lda	80h
	cpi	'C'
	rz
bad:	lxi	d,failed
print:	mvi	c,9
	call	5
	jmp	0
gate:	jmp	0
prompt:	db	'LABELS>$'
passed:	db	'HD CHECK OK$'
failed:	db	'HD CHECK FAILED$'
	end
