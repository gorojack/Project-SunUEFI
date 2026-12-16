"""Device profile definitions separating Xiaomi Pad 8 Pro (piano) and OnePlus Pad 2 Pro (erhai)."""

DEVICE_PROFILES = {
    'piano': {
        'codename': 'piano',
        'product_name': 'Xiaomi Pad 8 Pro',
        'pkg_name': 'pianoProduct',
        'template_name': 'pianoProbe',
        'fd_name': 'PianoUEFI-product.fd',
        'img_name': 'PianoUEFI-product.img',
        'zip_prefix': 'SunUEFI-Piano-',
        'dtb_compatible': 'xiaomi,piano',
        'fastboot_product': 'piano-sunuefi',
        'fastboot_serial': 'SunUEFI-piano',
        'acpi_oem_id': 'XIAOMI',
        'acpi_oem_table_id': 'PIANO   ',
        'display_width': 3200,
        'display_height': 2136,
        'boot_fingerprint_prefixes': (
            'Xiaomi/piano/piano:',
            'Xiaomi/piano_global/piano:',
            'Xiaomi/piano_eea/piano:',
        ),
        'selector_cflags': (),
    },
    'erhai': {
        'codename': 'erhai',
        'product_name': 'OnePlus Pad 2 Pro',
        'pkg_name': 'erhaiProduct',
        'template_name': 'erhai',
        'fd_name': 'ErhaiUEFI-product.fd',
        'img_name': 'ErhaiUEFI-product.img',
        'zip_prefix': 'SunUEFI-Erhai-',
        'dtb_compatible': 'oneplus,erhai',
        'fastboot_product': 'erhai-sunuefi',
        'fastboot_serial': 'SunUEFI-erhai',
        'acpi_oem_id': 'ONEPLS',
        'acpi_oem_table_id': 'ERHAI   ',
        'display_width': 3392,
        'display_height': 2400,
        'boot_fingerprint_prefixes': ('qti/sun/sun:',),
        'selector_cflags': (
            '-DPIANO_DISPLAY_WIDTH=3392U',
            '-DPIANO_DISPLAY_HEIGHT=2400U',
            '-DSUNUEFI_VOLUME_UP_RESIN=1',
            '-DSUNUEFI_SPLASH_DEVICE_ERHAI=1',
        ),
    },
}


def device_profile(device='piano'):
    """Return the configuration profile for a supported device codename."""
    if device not in DEVICE_PROFILES:
        raise ValueError(f'Unsupported device: {device}')
    return DEVICE_PROFILES[device]
