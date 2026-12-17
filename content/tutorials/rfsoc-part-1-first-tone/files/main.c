/*
 * main.c -- RF47-115 RFSoC Tutorial 01: "First tone"
 *
 * Bare-metal application for the Cortex-A53 (Vitis 2024.2, standalone).
 * Brings up the LMK04828 clock chip, starts RF-DAC tile 230 ("DAC tile 2"),
 * sets the fine-mixer NCO to 500 MHz and then offers a small UART menu.
 *
 * The PL feeds DAC tile 2, block 0 a constant I = 0x4000, Q = 0 (Section 11.6),
 * so the analog output at SMP XS5 "DACOUT_02" is a CW tone at the NCO frequency.
 *
 *   Start-up sequence : tutorial Section 12.4, steps 1-11 (marked below)
 *   Menu              : tutorial Section 12.4 -- f = frequency, i = inverse sinc,
 *                       v = output current, s = status
 *
 * Needs the board vendor's spi_ctrl.c / spi_ctrl.h (attached to the project)
 * with the 2024.2 edits listed in the tutorial (spi_ctrl_2024.2.diff), and the
 * BSP library libmetal (required by the RFDC driver).
 *
 * No platform.c is needed: on the A53 the standalone boot code has already
 * enabled the caches and the PS UART (115200 8N1) before main() runs.
 */

#include <stdio.h>
#include <stdlib.h>
#include "xparameters.h"
#include "xil_printf.h"
#include "sleep.h"
#include "xrfdc.h"
#include "spi_ctrl.h"

/* ------------------------------------------------------------------ constants */
#define DAC_TILE         2u      /* tile 230 in the schematic = index 2 in software */
#define DAC_BLOCK        0u      /* block 0 -> port vout20 -> SMP XS5 "DACOUT_02"    */
#define START_NCO_MHZ    500.0
#define NCO_LIMIT_MHZ    4000.0  /* menu accepts -fs ... +fs                         */
#define VOP_MIN_UA       2250u   /* XRFdc_SetDACVOP() limits, AC-coupled output      */
#define VOP_MAX_UA       40500u
#define LMK_LOCK_POLL_MS 10u
#define LMK_LOCK_TRIES   500u    /* 500 x 10 ms = 5 s time-out (PLL1 needs ~2.5 s)   */
#define TILE_STATE_RUN   15u     /* RFDC power-on state machine: 15 = running        */

/* ------------------------------------------------- vendor clock-chip helpers
 * These live in the vendor's spi_ctrl.c but are not declared in spi_ctrl.h. */
extern spi_device lmk04828_spi;
int32_t lmk04828_init(spi_device *spi);
int32_t spi_read24(spi_device *spi, uint32_t reg);
int32_t gpio_set_value(uint8_t gpio, uint8_t value);

static XRFdc rf;                 /* RFDC driver instance */

/* ------------------------------------------------------------------ helpers */

/* xil_printf has no %f: print a value with three decimals using integers. */
static void print_3dp(double v)
{
	long long x = (long long)(v * 1000.0 + (v >= 0 ? 0.5 : -0.5));
	if (x < 0) {
		xil_printf("-");
		x = -x;
	}
	xil_printf("%d.%03d", (int)(x / 1000), (int)(x % 1000));
}

/* Read one line from the UART with echo and backspace. Esc cancels (returns -1). */
static int read_line(char *buf, int len)
{
	int n = 0;
	for (;;) {
		char c = inbyte();
		if (c == '\r' || c == '\n') {
			if (n == 0)
				continue;        /* ignore the LF of a CR+LF pair */
			buf[n] = '\0';
			xil_printf("\r\n");
			return n;
		}
		if (c == 0x1b) {             /* Esc */
			xil_printf("  (cancelled)\r\n");
			return -1;
		}
		if ((c == 0x08 || c == 0x7f) && n > 0) {
			n--;
			xil_printf("\b \b");
			continue;
		}
		if (c >= ' ' && n < len - 1) {
			buf[n++] = c;
			outbyte(c);
		}
	}
}

static int lmk_locked(int *pll1, int *pll2)
{
	*pll1 = (spi_read24(&lmk04828_spi, 0x182) >> 1) & 1;   /* RB_PLL1_LD */
	*pll2 = (spi_read24(&lmk04828_spi, 0x183) >> 1) & 1;   /* RB_PLL2_LD */
	return *pll1 && *pll2;
}

/* Steps 10 and menu 'f': program the fine-mixer NCO and print what the driver kept. */
static int set_nco(double mhz)
{
	XRFdc_Mixer_Settings mix;

	if (XRFdc_GetMixerSettings(&rf, XRFDC_DAC_TILE, DAC_TILE, DAC_BLOCK, &mix) != XRFDC_SUCCESS)
		return XST_FAILURE;
	mix.Freq = mhz;                               /* MHz */
	mix.EventSource = XRFDC_EVNT_SRC_TILE;        /* apply on the update event below */
	if (XRFdc_SetMixerSettings(&rf, XRFDC_DAC_TILE, DAC_TILE, DAC_BLOCK, &mix) != XRFDC_SUCCESS)
		return XST_FAILURE;
	if (XRFdc_UpdateEvent(&rf, XRFDC_DAC_TILE, DAC_TILE, DAC_BLOCK, XRFDC_EVENT_MIXER) != XRFDC_SUCCESS)
		return XST_FAILURE;

	XRFdc_GetMixerSettings(&rf, XRFDC_DAC_TILE, DAC_TILE, DAC_BLOCK, &mix);
	xil_printf("NCO: requested ");
	print_3dp(mhz);
	xil_printf(" MHz, read back ");
	print_3dp(mix.Freq);
	xil_printf(" MHz\r\n");
	return XST_SUCCESS;
}

static void print_menu(void)
{
	xil_printf("\r\n[f] frequency  [i] inverse sinc  [v] output current  [s] status\r\n> ");
}

/* ------------------------------------------------------------------ menu commands */

static void cmd_frequency(void)
{
	char line[24];
	char *end;
	double mhz;

	xil_printf("NCO frequency in MHz (-4000 ... 4000, Esc = cancel): ");
	if (read_line(line, sizeof line) < 0)
		return;
	mhz = strtod(line, &end);
	if (end == line || mhz < -NCO_LIMIT_MHZ || mhz > NCO_LIMIT_MHZ) {
		xil_printf("Not a frequency between -4000 and 4000 MHz.\r\n");
		return;
	}
	if (set_nco(mhz) != XST_SUCCESS)
		xil_printf("ERROR: mixer update failed\r\n");
	else if (mhz > 2000.0 || mhz < -2000.0)
		xil_printf("Note: above fs/2 = 2000 MHz the NCO folds back -- see Experiment 3.\r\n");
}

static void cmd_invsinc(void)
{
	u16 mode = 0;

	XRFdc_GetInvSincFIR(&rf, DAC_TILE, DAC_BLOCK, &mode);
	mode = (mode == 0) ? 1 : 0;                   /* off -> first Nyquist -> off */
	if (XRFdc_SetInvSincFIR(&rf, DAC_TILE, DAC_BLOCK, mode) != XRFDC_SUCCESS) {
		xil_printf("ERROR: XRFdc_SetInvSincFIR failed\r\n");
		return;
	}
	XRFdc_GetInvSincFIR(&rf, DAC_TILE, DAC_BLOCK, &mode);
	xil_printf("Inverse sinc: %s\r\n", mode ? "ON (first Nyquist zone)" : "off");
}

static void cmd_current(void)
{
	char line[16];
	char *end;
	long ua;
	u32 now = 0;

	xil_printf("Output current in uA (%d ... %d, default 20000, Esc = cancel): ", VOP_MIN_UA, VOP_MAX_UA);
	if (read_line(line, sizeof line) < 0)
		return;
	ua = strtol(line, &end, 10);
	if (end == line || ua < (long)VOP_MIN_UA || ua > (long)VOP_MAX_UA) {
		xil_printf("Not a current between %d and %d uA.\r\n", VOP_MIN_UA, VOP_MAX_UA);
		return;
	}
	if (XRFdc_SetDACVOP(&rf, DAC_TILE, DAC_BLOCK, (u32)ua) != XRFDC_SUCCESS) {
		xil_printf("ERROR: XRFdc_SetDACVOP failed\r\n");
		return;
	}
	XRFdc_GetOutputCurr(&rf, DAC_TILE, DAC_BLOCK, &now);
	xil_printf("Output current: %d uA\r\n", (int)now);
}

static void cmd_status(void)
{
	XRFdc_IPStatus ip;
	XRFdc_BlockStatus blk;
	XRFdc_Mixer_Settings mix;
	u32 pll = 0, curr = 0;
	u16 isinc = 0;
	int p1, p2;

	XRFdc_GetIPStatus(&rf, &ip);
	XRFdc_GetPLLLockStatus(&rf, XRFDC_DAC_TILE, DAC_TILE, &pll);
	XRFdc_GetBlockStatus(&rf, XRFDC_DAC_TILE, DAC_TILE, DAC_BLOCK, &blk);
	XRFdc_GetMixerSettings(&rf, XRFDC_DAC_TILE, DAC_TILE, DAC_BLOCK, &mix);
	XRFdc_GetInvSincFIR(&rf, DAC_TILE, DAC_BLOCK, &isinc);
	XRFdc_GetOutputCurr(&rf, DAC_TILE, DAC_BLOCK, &curr);
	lmk_locked(&p1, &p2);

	xil_printf("LMK04828      : PLL1 lock = %d, PLL2 lock = %d\r\n", p1, p2);
	xil_printf("DAC tile 2    : state = %d (15 = running), tile PLL %s\r\n",
		   (int)ip.DACTileStatus[DAC_TILE].TileState,
		   pll == XRFDC_PLL_LOCKED ? "locked" : "NOT locked");
	xil_printf("Sample rate   : ");
	print_3dp(blk.SamplingFreq * 1000.0);         /* driver reports GHz */
	xil_printf(" MHz\r\nNCO           : ");
	print_3dp(mix.Freq);
	xil_printf(" MHz\r\nInverse sinc  : %s\r\n", isinc ? "ON" : "off");
	xil_printf("Output current: %d uA\r\n", (int)curr);
}

/* ------------------------------------------------------------------ main */

int main(void)
{
	XRFdc_Config *cfg;
	XRFdc_IPStatus ip;
	u32 pll = 0;
	int p1 = 0, p2 = 0, i;

	/* 1. Banner (caches and UART were set up by the BSP boot code) */
	xil_printf("\r\n=== RF47-115 - Tutorial 01 - First tone ===\r\n");

	/* 2. GPIO + SPI for the LMK04828 (vendor spi_ctrl.c). Note: this leaves LMK RESET high. */
	if (platform_init() != 0) {
		xil_printf("ERROR: platform_init (GPIO/SPI) failed\r\n");
		return XST_FAILURE;
	}

	/* 3. RFDC driver. In the 2024.2 system-device-tree flow LookupConfig takes the base address. */
#ifdef SDT
	cfg = XRFdc_LookupConfig(XPAR_XRFDC_0_BASEADDR);
#else
	cfg = XRFdc_LookupConfig(XPAR_XRFDC_0_DEVICE_ID);
#endif
	if (cfg == NULL || XRFdc_CfgInitialize(&rf, cfg) != XRFDC_SUCCESS) {
		xil_printf("ERROR: RFDC driver initialisation failed\r\n");
		return XST_FAILURE;
	}

	/* 4. Shut the tile down before touching its reference clock. */
	XRFdc_Shutdown(&rf, XRFDC_DAC_TILE, DAC_TILE);

	/* 5. LMK control lines: release reset (active high), select the TCXO path, SYNC low. */
	gpio_set_value(LMK_RESET, 0);
	usleep(10000);
	gpio_set_value(LMK_REF_SELECT0, 0);
	gpio_set_value(LMK_REF_SELECT1, 1);
	gpio_set_value(LMK_SYNC, 0);
	usleep(10000);

	/* 6. Program the LMK04828 register table (136 SPI writes). */
	xil_printf("LMK04828: programming registers ...\r\n");
	lmk04828_init(&lmk04828_spi);

	/* 6b. Turn on SPI read-back. The table puts the chip in 4-wire mode, where register
	 *     data comes out on a status pin, not on SDIO. On this board the FPGA's MISO pin
	 *     (K14) is wired to Status_LD2, which the table sets to "PLL2 lock" (0x16E = 0x13).
	 *     0x16E = 0x3B selects "SPI read-back, push-pull" instead (the vendor's own
	 *     commented-out line). Without it every read returns the pin's level: 0x00 or 0xFF.
	 *     The lock bits in 0x182/0x183 only update while that PLL's lock detector drives a
	 *     status pin, so Status_LD1 (0x15F) moves from "PLL1 lock" (0x0B) to
	 *     "PLL1 AND PLL2 lock" (0x1B). Status_LD1 only drives test net STATUS0. */
	spi_write24(&lmk04828_spi, 0x016E3B);
	spi_write24(&lmk04828_spi, 0x015F1B);
	{
		int type = (int)spi_read24(&lmk04828_spi, 0x003);   /* ID_DEVICE_TYPE  = 6     */
		int vhi  = (int)spi_read24(&lmk04828_spi, 0x00C);   /* ID_VNDR[15:8]   = 0x51  */
		int vlo  = (int)spi_read24(&lmk04828_spi, 0x00D);   /* ID_VNDR[7:0]    = 0x04  */
		xil_printf("LMK04828: device type = %d (expect 6), vendor ID = 0x%02x%02x (expect 0x5104)\r\n",
			   type, vhi, vlo);
	}

	/* 7. Wait for both LMK PLLs to lock, at most 5 s. PLL1 sits in holdover for ~2 s,
	 *    then locks; PLL2 locks to the VCXO almost at once. */
	for (i = 0; i < (int)LMK_LOCK_TRIES; i++) {
		if (lmk_locked(&p1, &p2))
			break;
		usleep(LMK_LOCK_POLL_MS * 1000);
	}
	xil_printf("LMK04828: PLL1 lock = %d   PLL2 lock = %d   (after %d ms)\r\n", p1, p2,
		   i * (int)LMK_LOCK_POLL_MS);
	if (!(p1 && p2)) {
		xil_printf("ERROR: LMK04828 did not report lock. Device type 0 or 255 above means SPI\r\n"
			   "       read-back is broken: check the EMIO pins (Section 11.10; MISO must be\r\n"
			   "       emio_spi1_m_i) and the SS tie-off (Step 11.8.4). Stopping.\r\n");
		return XST_FAILURE;
	}

	/* 8. Start the tile now that its 400 MHz reference is present. */
	if (XRFdc_StartUp(&rf, XRFDC_DAC_TILE, DAC_TILE) != XRFDC_SUCCESS) {
		xil_printf("ERROR: XRFdc_StartUp(DAC tile 2) failed\r\n");
		return XST_FAILURE;
	}

	/* 9. Verify: state machine at 15, tile PLL locked. */
	XRFdc_GetIPStatus(&rf, &ip);
	XRFdc_GetPLLLockStatus(&rf, XRFDC_DAC_TILE, DAC_TILE, &pll);
	xil_printf("DAC tile 2: StartUp OK, state = %d, PLL %s\r\n",
		   (int)ip.DACTileStatus[DAC_TILE].TileState,
		   pll == XRFDC_PLL_LOCKED ? "locked" : "NOT locked");
	if (ip.DACTileStatus[DAC_TILE].TileState != TILE_STATE_RUN || pll != XRFDC_PLL_LOCKED)
		xil_printf("WARNING: tile is not fully up -- see Troubleshooting (Section 16).\r\n");

	/* 10. Start-up NCO frequency. */
	if (set_nco(START_NCO_MHZ) != XST_SUCCESS)
		xil_printf("ERROR: could not set the NCO\r\n");

	/* 11. Menu loop. */
	print_menu();
	for (;;) {
		char c = inbyte();
		if (c == '\r' || c == '\n')
			continue;
		outbyte(c);
		xil_printf("\r\n");
		switch (c) {
		case 'f': case 'F': cmd_frequency(); break;
		case 'i': case 'I': cmd_invsinc();   break;
		case 'v': case 'V': cmd_current();   break;
		case 's': case 'S': cmd_status();    break;
		default:  xil_printf("Unknown key.\r\n"); break;
		}
		print_menu();
	}

	return 0;             /* not reached */
}
