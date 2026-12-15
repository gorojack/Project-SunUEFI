"""Check the erhai platform libraries against the captured xbl_config DTB."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from analyze_capture import parse_fdt, reg_ranges, text

MEMORY = ROOT / 'uefi/platforms/erhaiPkg/Library/MemoryMapLib/MemoryMapLib.c'
CONFIG = ROOT / 'uefi/platforms/erhaiPkg/Library/ConfigurationMapLib/ConfigurationMapLib.c'
XBL = ROOT / 'vendor/erhai/dtb/xbl-config.dtb'


def memory_entries():
    source = MEMORY.read_text()
    return {name: (int(base, 16), int(size, 16)) for name, base, size in
            re.findall(r'\{"(\w+)", (0x[0-9A-F]+), (0x[0-9A-F]+),', source)}


def config_entries():
    source = CONFIG.read_text()
    return {name: int(value, 16) for name, value in
            re.findall(r'\{"(\w+)", (0x[0-9A-F]+)\}', source)}


class ErhaiPlatformInputs(unittest.TestCase):
    def test_memory_map_comes_from_the_captured_fdt(self):
        nodes = parse_fdt(XBL.read_bytes())
        entries = memory_entries()
        labels = {'FD_Reserved'}
        for path, props in nodes.items():
            if not path.startswith(('/soc/memorymap/memory@', '/soc/registermap/memory@')):
                continue
            label = text(props['mem-label'])[0]
            if label == 'NOMAP':
                continue
            address, = reg_ranges(nodes, path)
            if label == 'UEFI_FD':
                # The product keeps its 3 MiB FD inside the captured 4 MiB window.
                self.assertEqual(entries['FD_Reserved'], (0xA7000000, 0x100000))
                self.assertEqual(entries['UEFI_FD'], (0xA7100000, 0x300000))
                labels.add(label)
                continue
            self.assertEqual(entries[label], (address['base'], address['size']), label)
            labels.add(label)
        self.assertEqual(set(entries), labels)

    def test_configuration_map_comes_from_the_captured_fdt(self):
        nodes = parse_fdt(XBL.read_bytes())
        params = nodes['/sw/uefi/int_param']
        entries = config_entries()
        self.assertEqual(entries['SecPagePoolCount'], int.from_bytes(params['SecPagePoolCount'], 'big'))
        self.assertEqual(entries['EnableSecurityHoleForSplashPartition'], 1)
        for name, value in params.items():
            if name in ('MaxCount', 'StrMaxCount'):
                continue
            if name in ('EnableLogFsSyncInRetail', 'EnableDisplayImageFv'):
                self.assertEqual(entries[name], 0, name)
            else:
                self.assertEqual(entries[name], int.from_bytes(value, 'big'), name)


if __name__ == '__main__':
    unittest.main()
