; Exercise automatic echo in both function 10 readers, then direct LIST.
	org	100h
	lxi	d,nowrap
	call	field
	lxi	d,wrap
	call	field
	mvi	c,5
	mvi	e,'!'
	call	5
	jmp	0
field:	mvi	c,9
	call	5
	lxi	d,buffer
	mvi	c,10
	call	5
	lxi	d,result
	mvi	c,9
	call	5
	lda	buffer+1
	cpi	2
	jnz	bad
	lxi	d,buffer+2
	mvi	c,9
	jmp	5
bad:	lxi	d,failed
	mvi	c,9
	call	5
	jmp	0
nowrap:	db	27,'w','PLAIN>','$'
wrap:	db	13,10,27,'v','EDIT>','$'
result:	db	13,10,'RESULT=','$'
failed:	db	'BAD COUNT','$'
buffer:	db	8,0,'$$$$$$$$$'
	end
