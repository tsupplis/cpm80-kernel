	title 'CP/M-80 IBM PC 320K BIOS'
	maclib map80
	org	biobase
	jmp	cold
	jmp	warm
	jmp	status
	jmp	conin
	jmp	conout
	jmp	conout	; list echoes to console
	jmp	conout	; punch echoes to console
	jmp	conin	; reader uses console
	jmp	home
	jmp	select
	jmp	settrk
	jmp	setsec
	jmp	setdma
	jmp	read
	jmp	write
	jmp	listst
	jmp	sectran

; Optional PC floppy interface follows the 17 standard BIOS jumps.
; DFORM checks the signature before calling through this entry.
	db	'DF32'
	jmp	native

cold:	xra	a
	sta	3
	sta	4
	jmp	start
warm:	lxi	sp,80h	; transient may leave its stack inside the CCP
	mvi	a,1	; restore the CCP from its native resident copy
	call	native
start:	lxi	sp,80h
	mvi	a,0c3h
	sta	0
	sta	5
	lxi	h,biobase+3
	shld	1
	lxi	h,dosbase+6
	shld	6
	lxi	b,80h
	call	setdma
	lda	4
	mov	c,a
	ei
	jmp	ccpbase

status:	mvi	a,2
	jmp	native
conin:	mvi	a,3
	jmp	native
conout:	mvi	a,4
	jmp	native
listst:	mvi	a,0ffh
	ret
home:	lxi	b,0
settrk:	mvi	a,10
	jmp	native
setsec:	mvi	a,11
	jmp	native
setdma:	mvi	a,12
	jmp	native
read:	mvi	a,13
	jmp	native
write:	mvi	a,14
native:	db	0edh,0edh,82h	; NEC CALLN 82h
	ret

; Drive A, 32 logical records per track, 2K blocks and 64 directory entries.
select:	lxi	h,0
	mov	a,c
	ora	a
	rnz
	lxi	h,dph
	ret
sectran:	mov	h,b
	mov	l,c
	ret
dph:	dw	0,0,0,0,dirbuf,dpb,checkv,allocv
dpb:	dw	32
	db	4,15,1
	dw	157,63
	db	80h,0
	dw	16,1
dirbuf:	ds	128
checkv:	ds	16
allocv:	ds	20
	end
