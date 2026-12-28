# HDMAINT for CP/M-80

HDMAINT.COM prepares one CP/M primary partition per physical hard disk
on the IBM PC V20/V30 port. Back up the entire disk before editing it.
The numbers 1 and 2 select BIOS units 80h and 81h. With two floppy drives
these normally appear as C and D.

## Install on a blank first disk

1. Boot the updated CP/M-80 floppy and stay in user 0 on A. Run `HDMAINT`.
2. Select disk 1. Check the reported geometry and free cylinder range.
3. Choose 1 to create. Enter a count of at least ten cylinders or press
   Return for the largest supported size. Review the range and type
   `YES` to initialize it. Other responses cancel.
4. After verification, copy the system with `PIP C:CPM.SYS=A:CPM.SYS`.
   Copy the commands you want, for example `PIP C:PIP.COM=A:PIP.COM`.
5. Remove the floppy and cold boot. The PC must present the disk as unit
   80h. The hard disk loader resides at segment 3000h and needs memory
   through 33FFFh. The PCE tests use 640 KiB. The default 128 KiB floppy
   configuration is too small for this hard disk loader.

For the optional selector, put the kernel in CPM80.SYS and the selector
in CPM.SYS instead. With the distribution floppy in A, use
`PIP C:CPM80.SYS=A:CPM.SYS` and `PIP C:CPM.SYS=A:CPMBOOT.SYS`.
Add CPM86.SYS in user 0 to offer both systems at startup.

## Menus

Enter a number and press Return, or press the corresponding function key.
At the first prompt, F1 selects disk 1 and F2 selects disk 2. At a menu,
Esc or an empty line exits and 9 returns to disk selection. Type `YES`
at the confirmation prompt to permit a write. Each run performs at most
one operation that changes the disk.

### No CP/M partition

| Key | Action |
| --- | --- |
| 1 | Quickly create a volume in the largest free cylinder range. Verify the system area and directory writes. |
| 2 | Create with a destructive surface test. Write and compare two patterns in each data zone. Assign verified spares to failed zones. |
| 3 | Choose a starting cylinder, then select quick or tested creation. The size limit stops at the next partition or capacity limit. |

Creation reserves cylinder zero for the partition table, writes the system
area and directory, then publishes the new partition in the MBR last.
Foreign partitions retain their active flags. A blank MBR receives the
bundled bootstrap. A blank first sector alone does not establish that the
disk is empty. Cancelling a surface test with Ctrl-C can leave overwritten
data in the selected free space. A failed system-area write or exhausted
spares prevents publication.

### Existing CP/M partition

| Key | Action |
| --- | --- |
| 1 | Verify the label through the BIOS and read every physical sector, including spares. Report unreadable sectors. Ctrl-C stops the scan. |
| 2 | Make CP/M the only active primary partition. Check that the system files exist first. |
| 3 | Delete only the DBh entry. Files become inaccessible. Deleting the active entry can leave no boot target. |
| 4 | Refresh the partition boot code and loader in place. Keep the MBR, active flags, setup, label, directory and files. |
| 5 | Replace the first 440 bytes of the MBR with the bundled bootstrap. This replaces any custom boot manager. Preserve the disk signature, partition entries and boot signature. |
| 6 | Copy a readable 2 KiB data zone to a spare and publish a new checksummed mapping. The first directory zone is zero. |
| 7 | Inspect the volume and its replacement map. A skipped entry marks an unusable spare. |
| 8 | Select an occupied primary slot to boot. Extended containers and inconsistent CHS starts are refused. |

**To update an existing hard disk**, back it up, boot the new floppy, run
`HDMAINT`, choose the disk and press F4. Verify the disk and cylinder range
before typing `YES`. Use a separate invocation of F5 only if you intend to
replace the MBR bootstrap. Neither action updates `CPM.SYS`. Remove the
floppy and cold boot to check the installed system.

F4 first saves the old sectors in memory. It writes and compares the loader,
then the secondary and primary boot copies. On CP/M-86 volumes starting at
cylinder zero, the MBR occupies sector 1. F4 updates the single boot copy in
sector 2 and leaves the MBR alone.

If a write or verification fails, F4 attempts to restore and verify the
affected sectors. All MBR updates, including activation, deletion and the
last step of creation, attempt to restore the original MBR on failure.
That recovery cannot undo initialization of the selected free space.
Power loss or a failed restore can still leave the disk unbootable.
Keep the backup and maintenance floppy available.

Verify is read-only. For intermittent errors, use F6 after making a backup.
All four original sectors must be readable. HDMAINT compares the spare with
the source, checks for a changed label or MBR, then updates the label.
It refuses duplicate mappings and exhausted spares. A failed label update
triggers an attempt to restore the previous label. Unreadable data requires
recovery from a backup. F6 cannot recreate missing bytes.

Writes require a floppy boot and a floppy as the current drive. Each
invocation makes at most one change. The utility refuses unknown unsigned
sector-zero contents, GPT protective entries, overlapping sector ranges
and multiple DBh entries. It treats uniform 00h, E5h or F6h sector zero as
uninitialized. A blank sector zero does not establish that the disk is empty.
Adjacent foreign partitions can share a cylinder. Creation reserves each
whole cylinder touched by any partition, including extended containers.
Logical partitions cannot be edited.

The BIOS must report 1–16 heads and 16–63 sectors per track, with 512-byte
sectors. The first cylinder of the partition holds the system area, the last
is reserved for spares. Allocation uses 2, 4 or 8 KiB blocks up to 31.5 MiB
before directory reservations and cylinder rounding. Older CP/M-86 kernels
may have lower capacity limits.

## Implementation and tests

The PL/M-80 application uses HDMAIN for the console, PART for MBR validation
and editing, and VOLUME for layout and verified I/O. HDIO is the 8080 adapter
to the existing DF32 gate. The updated native BIOS implements services
70h–73h for probe, geometry, sector read and sector write. Existing-volume
validation requires service 74h. DF32 service 3Ah lets the menu consume
Esc and function keys without changing programmable key assignments.
Numbered commands work with the earlier BIOS that returns 1 for 3Ah.

Service 74h takes the physical unit in DL and returns zero in AL on
success. It rereads the MBR and label into temporary storage. It checks
the cylinder range against the 32-bit partition boundaries, the label
checksum, geometry, disk parameters, directory reservations and remap
limits. Only SELDSK can publish the resulting translation state and DPB.
Validating another unit leaves the selected drive usable on either outcome.

The local `mbr.a86`, `bootsect.a86` and `loader.a86` sources and H86 checks
derive from the maintained CP/M-86 HDMAINT 1.2N reconstruction. These x86
stages run before CP/M-80 starts. The hard disk loader provides the resident
INT E0h file interface used by CPMBOOT. DFORM installs a separate floppy
boot track. Both paths load CPM.SYS and support the same selector.

The build checks the two sector signatures and the lengths of all three
stages. It concatenates them in MBR, partition boot and loader order.
`pcdev_bin2asm -m` emits data for ASM80 under the public symbol STAGES.

From the repository root run `make kernel` followed by
`make -C commands/hdmaint test`. This checks the isolated build and boot
payload, then runs the PCE cases on disposable copies of the private
kernel disk. The fault adapter and its diagnostic build stay under `tests/`.
