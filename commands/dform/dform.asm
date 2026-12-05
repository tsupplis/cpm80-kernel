	title 'DFORM - CP/M-80 320K floppy formatter'
; Port of the CP/M-86 DFORM ROM BIOS path. The kernel supplies the two
; boot stages at build time. The appended boot track is also the reference
; for read-back verification. Logical tracks 40..79 traverse head 1 backwards.
	org	100h
bdos	equ	5
	jmp	start
start:	lxi	sp,stack
	lxi	h,80h
	mov	b,m
	inx	h
	call	space
	jz	usage
	mov	a,m
	sui	'A'
	cpi	2
	jnc	usage
	sta	drive
	call	next
	jz	usage
	mov	a,m
	cpi	':'
	jnz	usage
	call	next
	call	space
	jz	parsed
	mov	a,m
	cpi	'['
	jnz	usage
	call	next
	jz	usage
option:	mov	a,m
	cpi	'3'
	jnz	flag
	lxi	d,cap
	mvi	c,3
digit:	mov	a,b
	ora	a
	jz	usage
	ldax	d
	cmp	m
	jnz	usage
	inx	d
	call	next
	dcr	c
	jnz	digit
	jmp	optend
flag:	cpi	'Q'
	jz	quick
	cpi	'V'
	jnz	usage
	mvi	a,1
	jmp	setopt
quick:	mvi	a,2
setopt:	mov	c,a
	lda	opts
	ora	c
	cpi	3
	jz	usage
	sta	opts
	call	next
optend:	mov	a,b
	ora	a
	jz	parsed
	mov	a,m
	cpi	']'
	jnz	option
	call	next
	call	space
	jnz	usage

; Page zero points to WBOOT (BIOS base+3). The 17 standard 3-byte
; entries end at BIOS base+51, hence WBOOT+48. The four-byte signature
; precedes a JMP entry. Patch the private fdcall operand once per launch.
; Locate the extension relative to JMP WBOOT. Older BIOSes exit here.
parsed:	lhld	1
	lxi	d,48
	dad	d
	lxi	d,sig
	mvi	b,4
match:	ldax	d
	cmp	m
	jnz	nobios
	inx	h
	inx	d
	dcr	b
	jnz	match
	shld	fdcall+1
	mvi	a,40h
	call	fdcall
	mov	b,a
	lda	drive
	cmp	b
	jnc	nodrive
	adi	'A'
	sta	letter
	lxi	d,confirm
	call	print
answer:	call	poll
	ora	a
	jz	answer
	cpi	3
	jz	cancel
	ani	5fh
	cpi	'N'
	jz	cancel
	cpi	'Y'
	jnz	answer
	lxi	d,fmtmsg
	call	print
	mvi	a,45h
	sta	op
fmtloop:	call	io
	call	advance
	jnz	fmtloop
	lxi	d,wrtmsg
	call	print
	mvi	a,43h
	sta	op
	lxi	h,image
	shld	bufptr
wrloop:	call	io
	lhld	bufptr
	lxi	d,512
	dad	d
	shld	bufptr
	call	incsec
	jnz	wrloop
	lda	opts
	cpi	2
	jz	unver
	lxi	d,vermsg
	call	print
	mvi	a,42h
	sta	op
	lxi	h,readbuf
	shld	bufptr
verloop:	call	io
	call	incsec
	jnz	verloop
	call	advance
	jnz	verloop
	lxi	d,success
	jmp	exitmsg
unver:	lxi	d,skipped
	jmp	exitmsg
usage:	lxi	d,help
	jmp	exitmsg
nobios:	lxi	d,oldbios
	jmp	exitmsg
nodrive:lxi	d,absent
	jmp	exitmsg
cancel:	lxi	d,cancelm
	call	print
	lda	touched
	ora	a
	jz	exit
partial:lxi	d,partmsg
exitmsg:call	print
exit:	jmp	0

; Return Z on end of command tail.
space:	mov	a,b
	ora	a
	rz
	mov	a,m
	cpi	' '
	jz	skip
	cpi	9
	rnz
skip:	call	next
	jmp	space
next:	inx	h
	dcr	b
	ret
print:	mvi	c,9
	jmp	bdos
poll:	mvi	c,6
	mvi	e,0ffh
	jmp	bdos
incsec:	lda	sector
	inr	a
	cpi	9
	jnz	savesec
	mvi	a,1
savesec:sta	sector
	ret
advance:lda	track
	inr	a
	cpi	80
	jnz	savetrk
	mvi	a,0
savetrk:sta	track
	ret

; Arguments to the native BIOS: A=operation, B=cylinder, C=sector
; (1..8), D=head, E=floppy, HL=512-byte guest buffer. A returns the
; ROM error status, or zero. FORMAT constructs its IDs on the native side.
; The default verify pass compares every byte, including the boot track.
; Five attempts per operation, including byte comparison on verify.
io:	mvi	a,5
	sta	retries
retry:	call	poll
	cpi	3
	jz	cancel
	lda	track
	mvi	d,0
	cpi	40
	jc	chs
	mov	c,a
	mvi	a,79
	sub	c
	inr	d
chs:	mov	b,a
	sta	cyl
	mov	a,d
	sta	head
	lda	sector
	mov	c,a
	lda	drive
	mov	e,a
	mvi	a,1
	sta	touched
	lhld	bufptr
	lda	op
	call	fdcall
	ora	a
	jnz	failed
	lda	op
	cpi	42h
	rnz
	lxi	h,readbuf
	lxi	b,512
	lda	track
	ora	a
	jnz	fillcmp
	lda	sector
	dcr	a
	add	a
	mov	d,a
	mvi	e,0
	push	h
	lxi	h,image
	dad	d
	xchg
	pop	h
bootcmp:ldax	d
	cmp	m
	jnz	mismatch
	inx	d
	inx	h
	dcx	b
	mov	a,b
	ora	c
	jnz	bootcmp
	ret
fillcmp:mov	a,m
	cpi	0e5h
	jnz	mismatch
	inx	h
	dcx	b
	mov	a,b
	ora	c
	jnz	fillcmp
	ret
mismatch:mvi	a,10h
failed:	sta	errcode
	lxi	h,retries
	dcr	m
	jnz	retry
	lxi	d,errmsg
	call	print
	lda	cyl
	call	hexout
	lxi	d,headmsg
	call	print
	lda	head
	call	hexout
	lxi	d,statmsg
	call	print
	lda	errcode
	call	hexout
	jmp	partial
hexout:	push	psw
	rrc
	rrc
	rrc
	rrc
	call	nibble
	pop	psw
nibble:	ani	0fh
	adi	'0'
	cpi	'9'+1
	jc	putch
	adi	7
putch:	mov	e,a
	mvi	c,2
	jmp	bdos
fdcall:	jmp	0

cap:	db	'320'
sig:	db	'DF32'
help:	db	13,10,'Usage: DFORM A: or B: [320V] or [320Q]',13,10,'$'
oldbios:db	13,10,'320K floppy BIOS required.',13,10,'$'
absent:	db	13,10,'Floppy drive not installed.',13,10,'$'
confirm:db	13,10,'Erase 320K floppy '
letter:	db	'A: (Y/N)? $'
fmtmsg:	db	13,10,'Formatting...',13,10,'$'
wrtmsg:	db	'Writing boot track...',13,10,'$'
vermsg:	db	'Verifying...',13,10,'$'
success:db	'Format complete. Verified.',13,10,'$'
skipped:db	'Format complete. Data was not verified.',13,10,'$'
cancelm:db	13,10,'Cancelled.',13,10,'$'
partmsg:db	13,10,'Disk may be partially formatted.',13,10,'$'
errmsg:	db	'Failed at cylinder $'
headmsg:db	', head $'
statmsg:db	', status $'
drive:	db	0
opts:	db	0
track:	db	0
sector:	db	1
bufptr:	dw	0
op:	db	0
touched:db	0
retries:db	0
cyl:	db	0
head:	db	0
errcode:db	0
	ds	96
stack:
readbuf:ds	512
	db	0	; HEXCOM materializes the reserved bytes before image
image:	equ	$
	end
