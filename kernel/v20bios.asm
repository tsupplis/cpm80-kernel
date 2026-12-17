	title 'CP/M-80 IBM PC 320K BIOS'
	maclib map80
	org	biobase
	jmp	cold
	jmp	warm
	jmp	status
	jmp	conin
	jmp	conout
	jmp	list
	jmp	punch
	jmp	reader
	jmp	home
	jmp	select
	jmp	settrk
	jmp	setsec
	jmp	setdma
	jmp	read
	jmp	write
	jmp	listst
	jmp	sectran

	; PCGATE also serves buffered console input and user changes.
	db	'DF32'
gateoff equ	$-pcgate
	jmp	native

	db	'Z802'		; resident RUNZ80 interface, version 2 (CCP at E100h)
zcall:	call	native		; 3Dh returns 1 for a hardware warm boot
	ora	a
	rz
	jmp	0

; Both execution engines enter native services at PCSTUB.
stuboff equ	$-pcstub
native:	db	0edh,0edh,82h	; NEC CALLN 82h
	ret

cold:	lxi	sp,80h	; native call below needs a valid 8080 stack
	xra	a
	sta	3
	call	native	; function 0: CP/M boot drive from loader DL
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
listst:	mvi	a,15
	jmp	native
list:	mvi	a,pclist
	jmp	send
punch:	mvi	a,6
send:	call	native
	ora	a
	rz
	sta	cmderr	; report failed output to the CCP before warm boot
	jmp	0
reader:	mvi	a,7
	call	native
	mov	h,a	; 00 success, FF error or cancellation
	ora	a
	mvi	a,1ah	; EOF for byte-only callers
	jnz	rxret
	mvi	a,pcrx
	call	native
rxret:	mov	l,a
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
	jmp	native

; Per-drive DPH scratch and allocation vectors belong to BDOS. Disk
; buffers may be shared. Native SELDSK supplies the label DPB for HDs;
; removable 320K drives use independent changed-media checksum vectors.
select:	mov	b,e	; BDOS login flag, bit 0 set on subsequent selects
	lxi	h,flpdpb
	lxi	d,hddpb
	mvi	a,9
	call	native
	lxi	h,0
	ora	a
	rz
	dcr	a
	jz	flpdph
	dcr	a
	lxi	h,hddph
	jmp	dphofs
flpdph:	mov	a,c
	lxi	h,dph
dphofs:	rlc
	rlc
	rlc
	rlc
	mov	e,a
	mvi	d,0
	dad	d
	ret
sectran:	mov	h,b
	mov	l,c
	ret
dph:	dw	0,0,0,0,dirbuf,flpdpb,checkv,allocv
	dw	0,0,0,0,dirbuf,flpdpb+15,checkv+64,allocv+45
	dw	0,0,0,0,dirbuf,flpdpb+30,checkv+128,allocv+90
	dw	0,0,0,0,dirbuf,flpdpb+45,checkv+192,allocv+135
hddph:	dw	0,0,0,0,dirbuf,hddpb,0,hdalv
	dw	0,0,0,0,dirbuf,hddpb+15,0,hdalv+512
dirbuf:	ds	128
checkv:	ds	256	; four removable disks, max 256 directory entries each
allocv:	ds	180	; four vectors for up to 355 blocks each
flpdpb:	ds	60	; one 15-byte DPB per floppy
hddpb:	ds	30
hdalv:	ds	1024	; two vectors for up to 4096 blocks each; ends at FFFFh
	end
