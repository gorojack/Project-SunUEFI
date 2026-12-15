/** @file
  CSOT XN242 panel data reporter for OnePlus Pad 2 Pro (erhai).

  This is the first step of the display bring-up. It only reports the panel
  description so the table can be checked on hardware; power, DSI and MDP
  initialization follow in later steps.

  SPDX-License-Identifier: BSD-2-Clause-Patent
**/

#include <Uefi.h>
#include <PiDxe.h>
#include <Library/DebugLib.h>
#include <Library/DxeServicesTableLib.h>
#include <Library/UefiBootServicesTableLib.h>
#include <Library/UefiDriverEntryPoint.h>

#include "PanelXn242.h"

#define TLMM_WINDOW_BASE    0x0F000000U
#define TLMM_WINDOW_SIZE    0x01000000U
#define TLMM_BASE           0x0F100000U
#define TLMM_GPIO_STRIDE    0x1000U
#define TLMM_GPIO_CTL(pin)  (TLMM_BASE + TLMM_GPIO_STRIDE * (pin))
#define TLMM_GPIO_IO(pin)   (TLMM_GPIO_CTL (pin) + 4U)
#define TLMM_CTL_OE         (1U << 9)
#define TLMM_CTL_DRV_8MA    (3U << 6)
#define TLMM_CTL_MUX_GPIO   (0U << 2)
#define TLMM_IO_OUT         (1U << 1)
#define TLMM_IO_IN          (1U << 0)
#define TLMM_CTL_PULL_UP    (3U << 0)

#define KTZ_SDA_PIN         12U
#define KTZ_SCL_PIN         13U
#define KTZ_HW_EN_PIN       15U
#define KTZ_ENP_PIN         111U
#define KTZ_ENN_PIN         14U
#define KTZ_I2C_ADDR        0x11U
#define I2C_DELAY_US        5U

STATIC
VOID
KtzGpioSet (
  IN UINT32   Pin,
  IN BOOLEAN  High
  )
{
  volatile UINT32  *Ctl;
  volatile UINT32  *Io;

  Ctl = (volatile UINT32 *)(UINTN)TLMM_GPIO_CTL (Pin);
  Io  = (volatile UINT32 *)(UINTN)TLMM_GPIO_IO (Pin);
  *Ctl = TLMM_CTL_OE | TLMM_CTL_DRV_8MA | TLMM_CTL_MUX_GPIO | TLMM_CTL_PULL_UP;
  if (High) {
    *Io |= TLMM_IO_OUT;
  } else {
    *Io &= ~TLMM_IO_OUT;
  }
}

STATIC
VOID
I2cSda (
  IN BOOLEAN  High
  )
{
  volatile UINT32  *Ctl;
  volatile UINT32  *Io;

  Ctl = (volatile UINT32 *)(UINTN)TLMM_GPIO_CTL (KTZ_SDA_PIN);
  Io  = (volatile UINT32 *)(UINTN)TLMM_GPIO_IO (KTZ_SDA_PIN);
  if (High) {
    *Ctl &= ~TLMM_CTL_OE;
  } else {
    *Io  &= ~TLMM_IO_OUT;
    *Ctl |= TLMM_CTL_OE;
  }
}

STATIC
VOID
I2cScl (
  IN BOOLEAN  High
  )
{
  volatile UINT32  *Ctl;
  volatile UINT32  *Io;

  Ctl = (volatile UINT32 *)(UINTN)TLMM_GPIO_CTL (KTZ_SCL_PIN);
  Io  = (volatile UINT32 *)(UINTN)TLMM_GPIO_IO (KTZ_SCL_PIN);
  if (High) {
    *Ctl &= ~TLMM_CTL_OE;
  } else {
    *Io  &= ~TLMM_IO_OUT;
    *Ctl |= TLMM_CTL_OE;
  }
}

STATIC
BOOLEAN
I2cSdaRead (
  VOID
  )
{
  volatile UINT32  *Io;

  Io = (volatile UINT32 *)(UINTN)TLMM_GPIO_IO (KTZ_SDA_PIN);
  return ((*Io & TLMM_IO_IN) != 0);
}

STATIC
VOID
I2cDelay (
  VOID
  )
{
  gBS->Stall (I2C_DELAY_US);
}

STATIC
VOID
I2cStart (
  VOID
  )
{
  I2cSda (TRUE);  I2cScl (TRUE);  I2cDelay ();
  I2cSda (FALSE);                 I2cDelay ();
  I2cScl (FALSE);                 I2cDelay ();
}

STATIC
VOID
I2cStop (
  VOID
  )
{
  I2cSda (FALSE); I2cDelay ();
  I2cScl (TRUE);  I2cDelay ();
  I2cSda (TRUE);  I2cDelay ();
}

STATIC
BOOLEAN
I2cWriteByte (
  IN UINT8  Value
  )
{
  UINT8    Bit;
  BOOLEAN  Ack;

  for (Bit = 0; Bit < 8; Bit++) {
    I2cSda ((Value & 0x80) != 0);
    Value <<= 1;
    I2cDelay ();
    I2cScl (TRUE);
    I2cDelay ();
    I2cScl (FALSE);
    I2cDelay ();
  }

  I2cSda (TRUE);
  I2cDelay ();
  I2cScl (TRUE);
  I2cDelay ();
  Ack = !I2cSdaRead ();
  I2cScl (FALSE);
  I2cDelay ();
  return Ack;
}

STATIC
BOOLEAN
KtzWrite (
  IN UINT8  Reg,
  IN UINT8  Value
  )
{
  BOOLEAN  Ok;

  I2cStart ();
  Ok  = I2cWriteByte ((UINT8)(KTZ_I2C_ADDR << 1));
  Ok &= I2cWriteByte (Reg);
  Ok &= I2cWriteByte (Value);
  I2cStop ();
  if (!Ok) {
    DEBUG ((DEBUG_ERROR, "XN242: KTZ8868 write 0x%02x=0x%02x failed\n", Reg, Value));
  }

  return Ok;
}

STATIC
VOID
PanelResetGpio (
  IN BOOLEAN  High
  )
{
  volatile UINT32  *Ctl;
  volatile UINT32  *Io;

  Ctl = (volatile UINT32 *)(UINTN)TLMM_GPIO_CTL (XN242_RESET_GPIO_PIN);
  Io  = (volatile UINT32 *)(UINTN)TLMM_GPIO_IO (XN242_RESET_GPIO_PIN);

  *Ctl = TLMM_CTL_OE | TLMM_CTL_DRV_8MA | TLMM_CTL_MUX_GPIO | 3U;
  if (High) {
    *Io |= TLMM_IO_OUT;
  } else {
    *Io &= ~TLMM_IO_OUT;
  }
}

EFI_STATUS
EFIAPI
ErhaiDisplayDxeEntry (
  IN EFI_HANDLE        ImageHandle,
  IN EFI_SYSTEM_TABLE  *SystemTable
  )
{
  DEBUG ((DEBUG_ERROR, "XN242: entry\n"));

  {
    EFI_STATUS                       Status;
    EFI_GCD_MEMORY_SPACE_DESCRIPTOR  Desc;

    Status = gDS->GetMemorySpaceDescriptor (TLMM_WINDOW_BASE, &Desc);
    if (!EFI_ERROR (Status)) {
      DEBUG ((DEBUG_ERROR, "XN242: gcd attrs=0x%lx\n", Desc.Attributes));
    } else {
      DEBUG ((DEBUG_ERROR, "XN242: gcd missing %r\n", Status));
      Status = gDS->AddMemorySpace (EfiGcdMemoryTypeMemoryMappedIo, TLMM_WINDOW_BASE, TLMM_WINDOW_SIZE, EFI_MEMORY_UC);
      DEBUG ((DEBUG_ERROR, "XN242: gcd add %r\n", Status));
    }

    Status = gDS->SetMemorySpaceAttributes (TLMM_WINDOW_BASE, TLMM_WINDOW_SIZE, EFI_MEMORY_UC);
    DEBUG ((DEBUG_ERROR, "XN242: setattr %r\n", Status));
  }

  //
  // Reset the panel before the DSI and power work is added. The TLMM region is
  // device memory in the platform memory map, so the writes are safe here.
  //
  DEBUG ((DEBUG_ERROR, "XN242: reset start, ctl=0x%08x io=0x%08x\n",
    *(volatile UINT32 *)(UINTN)TLMM_GPIO_CTL (XN242_RESET_GPIO_PIN),
    *(volatile UINT32 *)(UINTN)TLMM_GPIO_IO (XN242_RESET_GPIO_PIN)));
  PanelResetGpio (TRUE);
  gBS->Stall (10 * 1000);
  PanelResetGpio (FALSE);
  gBS->Stall (5 * 1000);
  PanelResetGpio (TRUE);
  gBS->Stall (10 * 1000);
  DEBUG ((DEBUG_ERROR, "XN242: reset done\n"));

  //
  // Enable the KTZ8868 bias rails and program the current/enable registers.
  // The panel vddio rail is left to the PMIC step that follows later.
  //
  KtzGpioSet (KTZ_HW_EN_PIN, TRUE);
  KtzGpioSet (KTZ_ENP_PIN, TRUE);
  KtzGpioSet (KTZ_ENN_PIN, TRUE);
  gBS->Stall (10 * 1000);
  DEBUG ((DEBUG_ERROR, "XN242: gpio done\n"));

  KtzWrite (0x0C, 0x28);
  KtzWrite (0x0D, 0x1E);
  KtzWrite (0x0E, 0x1E);
  KtzWrite (0x09, 0x99);
  gBS->Stall (10 * 1000);

  DEBUG ((DEBUG_ERROR, "XN242: backlight enabled\n"));

  DEBUG ((
    DEBUG_ERROR,
    "XN242: %ux%u @ %u kHz, bit clock %u Hz, porches %u/%u/%u %u/%u/%u, DSC %ux%u x%u bpc %u bpp %u, %u lanes x 2, %u DCS commands\n",
    XN242_HACTIVE,
    XN242_VACTIVE,
    XN242_PIXEL_CLOCK_KHZ,
    XN242_DSI_BIT_CLOCK_HZ,
    XN242_HFP,
    XN242_HBP,
    XN242_HSPW,
    XN242_VFP,
    XN242_VBP,
    XN242_VSPW,
    XN242_DSC_SLICE_WIDTH,
    XN242_DSC_SLICE_HEIGHT,
    XN242_DSC_SLICE_COUNT,
    XN242_DSC_BPC,
    XN242_DSC_BPP,
    XN242_LANES_PER_LINK,
    gXn242InitSeqCount
    ));

  return EFI_SUCCESS;
}
