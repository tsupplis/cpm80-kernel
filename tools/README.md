# Product build scripts

Host scripts used by `make dist`, including imported packaging helpers. Paths are relative to the repository root.

## Kernel and media

- [`tools/build_bdos_bindings.awk`](../tools/build_bdos_bindings.awk)
- [`tools/build_kernel_hex.py`](../tools/build_kernel_hex.py)
- [`tools/pack_media.py`](../tools/pack_media.py)
- [`tools/pack_floppy_320.py`](../tools/pack_floppy_320.py)
- [`tools/pack_floppy_order.py`](../tools/pack_floppy_order.py)

`pack_media.py` imports both floppy helpers.
