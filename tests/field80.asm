; BDOS 10 must finish without Return after an append or an insertion.
; Each field must be abcd. The final z belongs to the next input call.
	org	100h
	lxi	d,prompt
	mvi	c,9
	call	5
again:	lxi	h,0
	shld	buffer+2
	shld	buffer+4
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
	lxi	h,count
	dcr	m
	jnz	again
	mvi	c,1
	call	5
	cpi	'z'
	jnz	failed
	lxi	d,passed
	jmp	print
failed:	lxi	d,error
print:	mvi	c,9
	call	5
	jmp	0
count:	db	3
prompt:	db	'FIELDS>','$'
buffer:	db	4,0,0,0,0,0,0a5h
expect:	db	4,'abcd',0a5h
passed:	db	13,10,'FIELDS OK','$'
error:	db	13,10,'FIELDS FAILED','$'
	end
