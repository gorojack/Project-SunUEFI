#!/usr/bin/env python3
"""Rewrite erhai GPT entries 16..18 (macos_*) to sunuefi_esp + sunuefi_root, preserving userdata."""
import argparse
import json
from pathlib import Path
import struct
import uuid
import zlib

SECTOR = 4096
EFI_SYSTEM_GUID = uuid.UUID('C12A7328-F81F-11D2-BA4B-00A0C93EC93B').bytes_le
LINUX_FS_GUID = uuid.UUID('0FC63DAF-8483-4772-8E79-3D69D8477DE4').bytes_le


def crc32(data):
    return zlib.crc32(data) & 0xffffffff


def parse_header(sector):
    sig, rev, hsz, hcrc, res, cur_lba, alt_lba, first_lba, last_lba, disk_guid, part_lba, num_parts, part_sz, part_crc = struct.unpack(
        '<8s4I4Q16sQ3I', sector[:92])
    if sig != b'EFI PART' or hsz != 92 or part_sz != 128 or num_parts != 32:
        raise ValueError('Unexpected GPT header geometry')
    check = bytearray(sector[:92])
    check[16:20] = b'\0\0\0\0'
    if crc32(bytes(check)) != hcrc:
        raise ValueError('GPT header CRC32 mismatch')
    return {
        'cur_lba': cur_lba, 'alt_lba': alt_lba, 'first_lba': first_lba,
        'last_lba': last_lba, 'part_lba': part_lba, 'num_parts': num_parts,
        'part_sz': part_sz, 'part_crc': part_crc,
    }


def make_entry(type_guid, part_guid, start_lba, end_lba, name):
    encoded_name = name.encode('utf-16le')
    if len(encoded_name) > 72:
        raise ValueError('Partition name too long')
    return struct.pack('<16s16s3Q72s', type_guid, part_guid, start_lba, end_lba, 0, encoded_name.ljust(72, b'\0'))


def update_header(sector, entries_crc):
    buf = bytearray(sector)
    struct.pack_into('<I', buf, 88, entries_crc)
    struct.pack_into('<I', buf, 16, 0)
    struct.pack_into('<I', buf, 16, crc32(bytes(buf[:92])))
    return bytes(buf)


def rewrite(head_bytes, tail_bytes, output_dir):
    if len(head_bytes) < 34 * SECTOR or len(tail_bytes) < 33 * SECTOR:
        raise ValueError('Expected 34-sector head and 33-sector tail GPT captures')
    prim_hdr = head_bytes[SECTOR:2 * SECTOR]
    prim = parse_header(prim_hdr)
    entries = bytearray(head_bytes[prim['part_lba'] * SECTOR:(prim['part_lba'] + 1) * SECTOR])
    if crc32(bytes(entries)) != prim['part_crc']:
        raise ValueError('Primary partition entry array CRC mismatch')

    back_hdr = tail_bytes[-SECTOR:]
    back = parse_header(back_hdr)
    if back['cur_lba'] != prim['alt_lba'] or back['alt_lba'] != prim['cur_lba']:
        raise ValueError('Primary/backup GPT LBA mismatch')
    tail_base_lba = back['cur_lba'] - 32
    back_entries_off = (back['part_lba'] - tail_base_lba) * SECTOR
    if bytes(entries) != tail_bytes[back_entries_off:back_entries_off + SECTOR]:
        raise ValueError('Primary and backup partition arrays differ')

    names = []
    for i in range(18):
        e = entries[i * 128:(i + 1) * 128]
        ptype, _, s_lba, e_lba, _, name_b = struct.unpack('<16s16s3Q72s', e)
        names.append((i + 1, name_b.decode('utf-16le').rstrip('\0'), s_lba, e_lba))
    if names[14] != (15, 'userdata', 3617586, 56046385):
        raise ValueError(f'Unexpected userdata partition: {names[14]}')
    if [n[1] for n in names[15:18]] not in (
        ['macos_esp', 'macos_root', 'macos_data'],
        ['sunuefi_esp', 'sunuefi_root', ''],
    ):
        raise ValueError(f'Expected macos_* or sunuefi_* at 16..18, got {names[15:18]}')

    esp_start = 56047616
    esp_sectors = 1024 * 1024 * 1024 // SECTOR
    esp_end = esp_start + esp_sectors - 1
    root_start = esp_end + 1
    root_sectors = 64 * 1024 * 1024 * 1024 // SECTOR
    root_end = root_start + root_sectors - 1
    if root_end > prim['last_lba']:
        raise ValueError(f'New root end LBA {root_end} exceeds disk last_lba {prim["last_lba"]}')

    # Preserve entries 1..15 (including userdata) byte-for-byte.
    esp_uuid = uuid.uuid5(uuid.NAMESPACE_DNS, 'erhai.sunuefi.esp').bytes_le
    root_uuid = uuid.uuid5(uuid.NAMESPACE_DNS, 'erhai.sunuefi.root').bytes_le
    entries[15 * 128:16 * 128] = make_entry(EFI_SYSTEM_GUID, esp_uuid, esp_start, esp_end, 'sunuefi_esp')
    entries[16 * 128:17 * 128] = make_entry(LINUX_FS_GUID, root_uuid, root_start, root_end, 'sunuefi_root')
    entries[17 * 128:18 * 128] = b'\0' * 128

    new_entries_crc = crc32(bytes(entries))
    new_prim_hdr = update_header(prim_hdr, new_entries_crc)
    new_back_hdr = update_header(back_hdr, new_entries_crc)
    parse_header(new_prim_hdr)
    parse_header(new_back_hdr)

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / 'primary_header.bin').write_bytes(new_prim_hdr)
    (output_dir / 'primary_entries.bin').write_bytes(bytes(entries))
    (output_dir / 'backup_entries.bin').write_bytes(bytes(entries))
    (output_dir / 'backup_header.bin').write_bytes(new_back_hdr)

    plan = {
        'primary_header_lba': prim['cur_lba'],
        'primary_entries_lba': prim['part_lba'],
        'backup_entries_lba': back['part_lba'],
        'backup_header_lba': back['cur_lba'],
        'userdata_unchanged': True,
        'partitions_15_to_18': [
            {'index': 15, 'name': 'userdata', 'start_lba': 3617586, 'end_lba': 56046385},
            {'index': 16, 'name': 'sunuefi_esp', 'start_lba': esp_start, 'end_lba': esp_end, 'gib': 1},
            {'index': 17, 'name': 'sunuefi_root', 'start_lba': root_start, 'end_lba': root_end, 'gib': 64},
        ],
    }
    (output_dir / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
    return plan


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--head', type=Path, required=True)
    p.add_argument('--tail', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    plan = rewrite(args.head.read_bytes(), args.tail.read_bytes(), args.output)
    print(json.dumps(plan, indent=2))


if __name__ == '__main__':
    main()
