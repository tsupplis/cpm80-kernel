; Exercise the PC function 6 status extension on one queued key.
; The host also checks the status row after a direct function 32 call.
	org	100h
	mvi	e,12
	mvi	c,32
	call	5
	call	status
	ora	a
	jnz	failed
	lhld	1
	lxi	d,3	; WBOOT + 3 = BIOS CONST
	dad	d
	shld	poll+1
	lxi	d,prompt
	mvi	c,9
	call	5
poll:	call	0
	ora	a
	jz	poll
	call	status
	cpi	0ffh
	jnz	failed
	cmp	l
	jnz	failed
	mvi	e,0ffh
	mvi	c,6
	call	5
	cpi	'k'
	jnz	failed
	call	status
	ora	a
	jnz	failed
	lxi	d,success
	jmp	print
failed:	lxi	d,error
print:	mvi	c,9
	call	5
	jmp	0
status:	mvi	e,0feh
	mvi	c,6
	jmp	5
prompt:	db	'STATUS>','$'
success: db	13,10,'STATUS OK','$'
error:	db	13,10,'STATUS FAILED','$'
	end
