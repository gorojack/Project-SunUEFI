"""Prepare OnePlus Pad 2 Pro (erhai) NT36536 SPI touch firmware and config."""
import hashlib
import shutil
import struct


def prepare_erhai_touch(root, app, board_dtb):
    """Bind erhai NT36536 SPI touch wiring and firmware from the pinned board DTB."""
    from compose_piano_dtb import read_fdt

    tree = read_fdt(board_dtb)['tree']
    spi_node = '/soc/qcom,qupv3_1_geni_se@ac0000/spi@a90000'
    touch_node = spi_node + '/nt36536@0'
    if spi_node not in tree or touch_node not in tree:
        raise ValueError('Erhai NT36536 SPI node missing from board DTB')
    if tree[spi_node].get('reg') != struct.pack('>II', 0xa90000, 0x4000):
        raise ValueError('Erhai SPI touch controller register changed')
    touch = tree[touch_node]
    if (touch.get('compatible') != b'novatek,nf_nt36536\0' or
            struct.unpack('>I', touch['cs-gpio'][4:8])[0] != 51 or
            struct.unpack('>I', touch['irq-gpio'][4:8])[0] != 162):
        raise ValueError('Erhai NT36536 wiring changed')
    max_x, max_y = struct.unpack('>II', touch['touchpanel,panel-coords'])
    fw = touch['firmware-data-0']
    digest = hashlib.sha256(fw).hexdigest()
    expected_sha = '3e3596895975b28459b1937ea35c819b96386b82cbdcc9c61592af8488db702b'
    if len(fw) != 0x3f000 or digest != expected_sha:
        raise ValueError('Erhai NT36536 firmware changed from pinned DTB')
    ilm_bin, ilm_sram, ilm_size = struct.unpack_from('<3I', fw, 0)
    dlm_bin, dlm_sram, dlm_size = struct.unpack_from('<3I', fw, 12)
    ilm_crc, dlm_crc = struct.unpack_from('<2I', fw, 0x18)
    c0_sram, c0_size, c0_bin, c0_crc = struct.unpack_from('<4I', fw, 0xf0)
    c1_sram, c1_size, c1_bin, c1_crc = struct.unpack_from('<4I', fw, 0x1f0)
    pid = struct.unpack_from('<H', fw, 0x3d022)[0]
    header = (
        '// Generated from erhai board DTB NT36536 firmware-data-0, not tracked\n#pragma once\n'
        '#define Y700_TOUCH_FRAME_BYTES 108U\n'
        '#define Y700_TOUCH_EVENT 0x130900U\n'
        f'#define Y700_TOUCH_FW_BYTES 0x{len(fw):x}U\n'
        f'#define Y700_TOUCH_MAX_X {max_x}U\n'
        f'#define Y700_TOUCH_MAX_Y {max_y}U\n'
        f'#define Y700_TOUCH_PID 0x{pid:04x}U\n'
        f'#define Y700_TOUCH_PART_ILM_SIZE 0x{ilm_size:06x}U\n'
        f'#define Y700_TOUCH_PART_ILM_CRC  0x{ilm_crc:08x}U\n'
        f'#define Y700_TOUCH_PART_DLM_SIZE 0x{dlm_size:06x}U\n'
        f'#define Y700_TOUCH_PART_DLM_CRC  0x{dlm_crc:08x}U\n'
        f'#define Y700_TOUCH_PART_C0_SRAM  0x{c0_sram:06x}U\n'
        f'#define Y700_TOUCH_PART_C0_CRC   0x{c0_crc:08x}U\n'
        f'#define Y700_TOUCH_PART_C1_SRAM  0x{c1_sram:06x}U\n'
        f'#define Y700_TOUCH_PART_C1_CRC   0x{c1_crc:08x}U\n'
        f'#define Y700_TOUCH_NODE "{spi_node}"\n'
        'STATIC CONST UINT8 mY700TouchFirmware[]={\n'
    )
    header += ''.join(','.join(f'0x{b:02x}' for b in fw[i:i + 24]) + ',\n' for i in range(0, len(fw), 24)) + '};\n'
    (app / 'Y700TouchConfig.h').write_text(header)
    for name in ('Y700Touch.c', 'Y700Touch.h', 'Y700TouchDecode.h', 'Y700TouchFirmware.inc'):
        shutil.copyfile(root / 'uefi/platforms/y700Pkg' / name, app / name)
    return {'source': 'vendor/erhai/dtb/erhai.dtb', 'sha256': digest, 'bytes': len(fw), 'raw_max': [max_x, max_y]}
