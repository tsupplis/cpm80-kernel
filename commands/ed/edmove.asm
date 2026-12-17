; ED 2.0 MOVGAP. PL/M passes the move flag in C and .MEMORY in DE.
; FRONT and BACK bound the gap. FIRST and LAST are relative to .MEMORY.
; Moving copies bytes across the gap. Deleting skips the copy.
; EDDIR = 1 moves forward. EDLINE counts lines before the gap, plus one.
        name    edmove
        public  movgap,front,back,first,last,edline,eddir

        dseg
front:  ds      2
back:   ds      2
first:  ds      2
last:   ds      2
edline: ds      2
eddir:  ds      1
mvflag: ds      1

        cseg
forward equ     1
lf      equ     0ah

movgap:
        push    d       ; save the buffer base for conversion back to offsets
	lxi	h,mvflag
	mov	m,c	;1 = move data
	lhld	front
	dad	d	;memory+front
	push	h
	lhld	back
	dad	d
	push	h
	lda	eddir
	cpi	forward
	jnz	moveback
	lhld	last
	mov	a,c	;mvflag to a
	rar
	jc	moveforw
;	set back to last
	shld	back
	pop	h
	pop	h
	pop	d
	ret
;
moveforw:
	dad	d	;memory+last
	mov	b,h
	mov	c,l
	pop	h
	pop	d	;bc=last, de=front, hl=back
movef:	mov	a,l	;back < last?
	sub	c
	mov	a,h
	sbb	b	;cy if true
	jnc	emove
	inx	h	;back=back+1
	mov	a,m	;char to a
	cpi	lf	;end of line?
	jnz	notlff
	push	h
	lhld	edline
	inx	h	;edline=edline+1
	shld	edline
	pop	h
notlff:
	stax	d	;to front
	inx	d	;front=front+1
	jmp	movef

moveback:
	lhld	first
	dad	d	;memory+first
	mov	b,h
	mov	c,l
	pop	h
	pop	d	;bc=first, de=front, hl=back
moveb:	mov	a,c	;first < front?
	sub	e
	mov	a,b
	sbb	d	;cy if true
	jnc	emove
	dcx	d	;front=front-1
	ldax	d	;char to a
	cpi	lf
	jnz	notlfb
	push	h
	lhld	edline
	dcx	h	;edline=edline-1
	shld	edline
	pop	h
notlfb:	push	psw	;save char
	lda	mvflag
	rar
	jnc	nomove
	pop	psw
	mov	m,a	;store to back
	dcx	h
	jmp	moveb
nomove:	pop	psw
	jmp	moveb
;
emove:	pop	b	; bc = buffer base
	push	d
	xra	a
	sub	c
	mov	e,a
	mvi	a,0
	sbb	b
	mov	d,a	; de = -base
	dad	d	;relative value of back
	shld	back
	pop	h
	dad	d	;relative value of front
	shld	front
	ret
	end
