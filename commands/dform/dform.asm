	title 'DFORM - CP/M-80 PC floppy formatter'
; Port of the CP/M-86 DFORM ROM BIOS path. The kernel supplies the two
; boot stages at build time. The appended boot track is also the reference
; for read-back verification. Logical tracks on head 1 traverse cylinders backwards.
	org	100h
bdos	equ	5
	jmp	start
start:	lxi	sp,stack
	lxi	d,banner
	call	print
	lxi	h,80h
	mov	b,m
	inx	h
	call	space
	jz	usage
	mov	a,m
	ani	5fh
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
group:	call	space
	jz	parsed
	mov	a,m
	cpi	'['
	jnz	usage
	call	next
	jz	usage
option:	mov	a,m
	lxi	d,size320
	cpi	'3'
	jz	capacity
	lxi	d,size720
	cpi	'7'
	jz	capacity
	lxi	d,size1440
	cpi	'1'
	jnz	flag
capacity:
	lda	gotcap
	ora	a
	jnz	usage
	inr	a
	sta	gotcap
	xchg
	shld	sizeptr
	xchg
digit:	ldax	d
	cpi	'$'
	jz	optend
	mov	c,a
	mov	a,b
	ora	a
	jz	usage
	mov	a,c
	cmp	m
	jnz	usage
	call	next
	inx	d
	jmp	digit
flag:	ani	5fh
	cpi	'Q'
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
	cpi	' '
	jz	group
	cpi	9
	jz	group
	cpi	']'
	jnz	option
	call	next
	jmp	group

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
	; Copy the selected geometry after its printable, $-terminated name.
	lhld	sizeptr
skipcap: mov	a,m
	inx	h
	cpi	'$'
	jnz	skipcap
	lxi	d,bias
	mvi	b,6
getgeom: mov	a,m
	stax	d
	inx	h
	inx	d
	dcr	b
	jnz	getgeom
	lda	bias
	ora	a
	jz	getdrv
	mvi	a,41h	; older DF32 BIOSes return 1 (320K only)
	call	fdcall
	lxi	h,capbit
	ana	m
	jz	nobios
	mvi	a,1
	sta	image+510
	lda	marker
	sta	image+511
getdrv:	mvi	a,40h
	call	fdcall
	mov	b,a
	lda	drive
	cmp	b
	jnc	nodrive
	adi	'A'
	sta	letter
	lxi	d,confirm
	call	print
	lhld	sizeptr
	xchg
	call	print
	lxi	d,flpmsg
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
	lda	bias
	adi	45h
	sta	op
fmtloop:	call	io
	call	advance
	jnz	fmtloop
	lxi	d,wrtmsg
	call	print
	lda	bias
	adi	43h
	sta	op
	lxi	h,image
	shld	bufptr
wrloop:	call	io
	lda	sector
	cpi	8
	jz	wrend
	lhld	bufptr
	lxi	d,512
	dad	d
	shld	bufptr
	call	incsec
	jmp	wrloop
wrend:	mvi	a,1
	sta	sector
	lda	opts
	cpi	2
	jz	unver
	lxi	d,vermsg
	call	print
	lda	bias
	adi	42h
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
	lxi	h,seclim
	cmp	m
	jnz	savesec
	mvi	a,1
savesec:sta	sector
	ret
advance:lda	track
	inr	a
	lxi	h,trklim
	cmp	m
	jnz	savetrk
	mvi	a,0
savetrk:sta	track
	ret

; Arguments to the native BIOS: A=operation, B=cylinder, C=sector
; (one based), D=head, E=floppy, HL=512-byte guest buffer. A returns the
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
	lxi	h,cyls
	cmp	m
	jc	chs
	mov	c,a
	lda	trklim
	dcr	a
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
	ani	0fh
	cpi	2
	rnz
	lxi	h,readbuf
	lxi	b,512
	lda	track
	ora	a
	jnz	fillcmp
	lda	sector
	cpi	9
	jnc	fillcmp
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

; Name, BIOS operation bias, cylinders, logical tracks, sector limit,
; boot marker, capability bit. The 320K boot image is already marked.
size320: db	'320$',0,40,80,9,1,1
size720: db	'720$',10h,80,160,10,72,2
size1440: db	'1440$',20h,80,160,19,144,4
sizeptr: dw	size320
gotcap:	db	0
bias:	ds	1
cyls:	ds	1
trklim:	ds	1
seclim:	ds	1
marker:	ds	1
capbit:	ds	1
sig:	db	'DF32'
banner: db	13,10,'CP/M-80 FLOPPY FORMATTER VER 1.0N',13,10,'$'
help:	db	'USAGE: DFORM drive: { [options] ... }',13,10,13,10
	db	'  A: or B:  Target floppy drive (required)',13,10
	db	'  320       Double-sided, 320K (default)',13,10
	db	'  720/1440  Double-sided, 720K or 1440K',13,10
	db	'  V         Verify after formatting (default)',13,10
	db	'  Q         Quick format: skip verification',13,10
	db	'  Combine options: [720V] or [720] [V; closing ] is optional.',13,10
	db	'  Examples: DFORM A:[720V]   DFORM B: [V',13,10,'$'
oldbios:db	13,10,'Selected floppy format requires a compatible BIOS.',13,10,'$'
absent:	db	13,10,'Floppy drive not installed.',13,10,'$'
confirm:db	13,10,'Erase $'
flpmsg: db	'K floppy '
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