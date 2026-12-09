	title 'CP/M-80 IBM PC 320K BIOS'
	maclib map80
	maclib bdosusr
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

; Only the installed PC BDOS dispatches function 10 here. The archived
; image and the page-zero BDOS entry stay intact. DE is the caller buffer.
	db	'Z802'		; resident RUNZ80 interface, version 2 (CCP at E100h)
zcall:	call	native		; 3Dh returns 1 for a hardware warm boot
	ora	a
	rz			; native editor accepted the line
	dcr	a
	jz	0		; historical Ctrl-C warm boot
	dcr	a
	jz	oldread		; application uses the original BDOS reader
	sta	ccpread		; gate keyboard cancellation for this CCP read
	call	oldread
	xra	a
	sta	ccpread
	ret
linein:	mvi	a,3eh
	jmp	zcall
ccpread: db	0

cold:	lxi	h,linein
	shld	fnbase+20	; install once; warm boot only restores CCP
	lxi	sp,80h	; native call below needs a valid 8080 stack
	xra	a
	sta	3
	call	native	; function 0: CP/M boot drive from loader DL
	sta	4
	jmp	start
warm:	xra	a
	sta	ccpread
	lxi	sp,80h	; transient may leave its stack inside the CCP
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
	call	native
	cpi	3
	rnz
	lda	ccpread
	ora	a
	mvi	a,3
	rz
	mvi	c,'^'
	call	conout
	mvi	c,'C'
	call	conout
	jmp	0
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

; Per-drive DPH scratch and allocation vectors belong to BDOS. Disk
; buffers may be shared. Native SELDSK supplies the label DPB for HDs;
; removable 320K drives use independent changed-media checksum vectors.
select:	mov	b,e	; BDOS login flag, bit 0 set on subsequent selects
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
flpdpb:	ds	60	; one 15-byte DPB per floppy, directly before hddpb
hddpb:	ds	30
hdalv:	ds	1024	; two vectors for up to 4096 blocks each; ends at FFFFh
	end
