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
	call	selc
	jz	bad
	call	sector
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
	; A raw write to D must leave C readable. A write to C must
	; force SELDSK to inspect its damaged label on the next select.
	mvi	e,81h
	call	probe
	call	readc
	mvi	e,80h
	call	probe
	call	selc
	jnz	bad
	lxi	d,passed
	jmp	print
; Track 12 is cylinder 3, head 0 of this disposable 4-head disk.
; Write four distinguishable records, then read all 68 records on this
; track. The host seeded the other 16 sectors with their record numbers.
; The host also checks the actual sector and the ROM transfer sequence.
sector:	lxi	b,12
	mvi	a,10
	call	gate
	lxi	b,80h
	mvi	a,12
	call	gate
	lxi	b,0
putrec:	mvi	a,11
	call	gate
	lxi	h,80h
fill:	mov	m,c
	inr	l
	jnz	fill
	mvi	a,14
	call	gate
	ora	a
	jnz	bad
	inr	c
	mov	a,c
	cpi	4
	jnz	putrec
	lxi	b,0
getrec:	mvi	a,11
	call	gate
	mvi	a,13
	call	gate
	ora	a
	jnz	bad
	lda	80h
	cmp	c
	jnz	bad
	inr	c
	mov	a,c
	cpi	68
	jnz	getrec
	ret
selc:	lxi	b,2
	lxi	d,0
select:	call	0
	mov	a,h
	ora	l
	ret
; Cylinder 31 is outside both partitions on the disposable test disks.
probe:	mvi	d,0
	lxi	b,1f01h
	lxi	h,buf
	mvi	a,72h
	call	gate
	ora	a
	jnz	bad
	mov	m,e
	mvi	a,73h
	call	gate
	ora	a
	jnz	bad
	ret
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
buf:	ds	512
	end
