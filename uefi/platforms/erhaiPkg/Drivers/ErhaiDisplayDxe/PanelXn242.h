/** @file
  CSOT XN242 panel description for OnePlus Pad 2 Pro (erhai).

  Timings, DSC configuration and the DCS power-on sequence are taken from the
  mainline panel-novatek-nt36536 driver (csot_xn242_desc) and the erhai device
  tree. The driver skeleton only reports this data; panel power, DSI and MDP
  bring-up are added in later steps.

  SPDX-License-Identifier: BSD-2-Clause-Patent
**/

#ifndef PANEL_XN242_H_
#define PANEL_XN242_H_

#include <Uefi.h>

#define XN242_HACTIVE            3392
#define XN242_VACTIVE            2400
#define XN242_HTOTAL_120HZ       3684
#define XN242_VTOTAL_120HZ       2658
#define XN242_PIXEL_CLOCK_KHZ    1175049
#define XN242_HFP                50
#define XN242_HBP                64
#define XN242_HSPW               32
#define XN242_VFP                26
#define XN242_VBP                230
#define XN242_VSPW               2
#define XN242_DSI_BIT_CLOCK_HZ   1362587212
#define XN242_DSI_TRAFFIC_MODE   1
#define XN242_LP11_AT_INIT       1
#define XN242_LANES_PER_LINK     4
#define XN242_DUAL_DSI           1
#define XN242_COLOR_DEPTH        24

#define XN242_DSC_VERSION_MAJOR  1
#define XN242_DSC_VERSION_MINOR  2
#define XN242_DSC_SLICE_WIDTH    848
#define XN242_DSC_SLICE_HEIGHT   20
#define XN242_DSC_SLICE_COUNT    2
#define XN242_DSC_BPC            8
#define XN242_DSC_BPP            8
#define XN242_DSC_BLOCK_PRED     1

#define XN242_RESET_GPIO_PIN     98
#define XN242_BACKLIGHT_I2C_ADDR 0x11
#define XN242_BACKLIGHT_MAX      0x7FF

typedef struct {
  UINT8     Cmd;
  UINT8     Data[32];
  UINT8     DataLen;
  UINT16    DelayMs;
} XN242_DCS_SEQ;

extern CONST XN242_DCS_SEQ  gXn242InitSeq[];
extern CONST UINTN          gXn242InitSeqCount;

#endif
