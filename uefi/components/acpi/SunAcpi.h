// SPDX-License-Identifier: BSD-2-Clause-Patent
#ifndef SUN_ACPI_H_
#define SUN_ACPI_H_

#include <IndustryStandard/Acpi63.h>

#ifdef SUNUEFI_DEVICE_ERHAI
#define SUN_ACPI_OEM_TABLE_ID  SIGNATURE_64 ('E', 'R', 'H', 'A', 'I', ' ', ' ', ' ')
#else
#define SUN_ACPI_OEM_TABLE_ID  SIGNATURE_64 ('P', 'I', 'A', 'N', 'O', ' ', ' ', ' ')
#endif

#define SUN_ACPI_HEADER(Signature, TableType, Revision)           \
  { Signature, sizeof (TableType), Revision, 0,                    \
    { 'S', 'U', 'N', 'U', 'E', 'F' },                              \
    SUN_ACPI_OEM_TABLE_ID, 1,                                      \
    SIGNATURE_32 ('S', 'U', 'E', 'F'), 1 }

#endif
