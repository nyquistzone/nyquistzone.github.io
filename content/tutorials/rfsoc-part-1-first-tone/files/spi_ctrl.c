/******************************************************************************/
/***************************** Include Files **********************************/
/******************************************************************************/
#include "spi_ctrl.h"
#include "xgpiops.h"



static XSpiPs_Config 	*spi_config;
static XSpiPs			spi_instance, spi_instance_id0, spi_instance_id1;


spi_device lmk04828_spi = {
	XPAR_PSU_SPI_1_BASEADDR,	// base_address
	XPAR_PSU_SPI_1_DEVICE_ID,	// device_id
	2, 							// chip_select
	0, 							// cpha
	0, 							// cpol
	0							// id_no
};

uint32_t lmk04828_init_data[] = {
		0x000090,
		0x000010,
		0x000200,
		0x000306,
		0x0004D0,
		0x00055B,
		0x000600,
		0x000C51,
		0x000D04,
		0x010006,
		0x010155,
		0x010255,
		0x010300,
		0x010422,
		0x010500,
		0x0106F0,
		0x010755,
		0x010806,
		0x010955,
		0x010A55,
		0x010B00,
		0x010C22,
		0x010D00,
		0x010EF0,
		0x010F15,
		0x011006,
		0x011155,
		0x011255,
		0x011300,
		0x011422,
		0x011500,
		0x0116F0,
		0x011715,
		0x011806,
		0x011955,
		0x011A55,
		0x011B00,
		0x011C22,
		0x011D00,
		0x011EF0,
		0x011F15,
		0x012006,
		0x012155,
		0x012255,
		0x012300,
		0x012422,
		0x012500,
		0x0126F0,
		0x012735,
		0x012806,
		0x012955,
		0x012A55,
		0x012B00,
		0x012C22,
		0x012D00,
		0x012EF0,
		0x012F15,
		0x013006,
		0x013155,
		0x013255,
		0x013300,
		0x013422,
		0x013500,
		0x0136F0,
		0x013715,
		0x013800,
		0x013903,
		0x013A01,
		0x013BE0,
		0x013C00,
		0x013D08,
		0x013E03,
		0x013F00,
		0x014003,
		0x014100,
		0x014200,
		0x014351,
		0x0144FF,
		0x01457F,
		0x014620,
		0x01472F,
		0x014802,
		0x014942,
		0x014A02,
		0x014B16,
		0x014C00,
		0x014D00,
		0x014EC0,
		0x014F7F,
		0x015003,
		0x015102,
		0x015200,
		0x015300,
		0x015478,
		0x015500,
		0x015678,
		0x015700,
		0x015896,
		0x015905,
		0x015ADC,
		0x015BD4,
		0x015C20,
		0x015D00,
		0x015E00,
		0x015F0B,
		0x016000,
		0x016101,
		0x016244,
		0x016300,
		0x016400,
		0x01650C,
		0x0171AA,
		0x017202,
		0x017C15,
		0x017D33,
		0x016600,
		0x016700,
		0x01680C,
		0x016959,
		0x016A20,
		0x016B00,
		0x016C00,
		0x016D00,
		0x016E13,
		0x017300,
		0x018200,
		0x018300,
		0x018400,
		0x018500,
		0x018800,
		0x018900,
		0x018A00,
		0x018B00,
		0x1FFD00,
		0x1FFE00,
		0x1FFF53

		};

int32_t spi_write_and_read(spi_device *dev, uint8_t *data, uint8_t bytes_number)
{
	uint32_t initss;
	spi_instance = dev->device_id == 0 ? spi_instance_id0 : spi_instance_id1;
	initss = XSpiPs_ReadReg(dev->base_address, XSPIPS_CR_OFFSET);
	initss = initss & (uint32_t)(~XSPIPS_CR_SSCTRL_MASK);
	initss = initss | (0x7 << XSPIPS_CR_SSCTRL_SHIFT);
	XSpiPs_WriteReg(dev->base_address, XSPIPS_CR_OFFSET, initss);

	XSpiPs_SetOptions(&spi_instance, XSPIPS_MASTER_OPTION |
			XSPIPS_DECODE_SSELECT_OPTION | XSPIPS_FORCE_SSELECT_OPTION |
			((dev->cpol == 1) ? XSPIPS_CLK_ACTIVE_LOW_OPTION : 0) |
			((dev->cpha == 1) ? XSPIPS_CLK_PHASE_1_OPTION : 0));

	XSpiPs_SetSlaveSelect(&spi_instance, (uint8_t) 0x7);

	XSpiPs_SetClkPrescaler(&spi_instance, XSPIPS_CLK_PRESCALE_64);

	XSpiPs_SetSlaveSelect(&spi_instance,  (uint8_t) dev->chip_select);
/////////////////////////////////////////sendbuf  rev buf
	XSpiPs_PolledTransfer(&spi_instance, data, data, bytes_number);
	XSpiPs_SetSlaveSelect(&spi_instance,  (uint8_t) 0x7);

	return 0;
}

//int ADCWriteReg( )
//{
//
//};


//void SpiPs_Read(u8 *ReadBuffer,int ByteCount)
//{
//	int Count;
//	u32 StatusReg;
//
//
//	do{
//		StatusReg = XSpiPs_ReadReg(SpiInstance.Config.BaseAddress,
//					XSPIPS_SR_OFFSET);
//	}while(!(StatusReg & XSPIPS_IXR_RXNEMPTY_MASK));
//
//	/*
//	 * Reading the Rx Buffer
//	 */
//	for(Count = 0; Count < ByteCount; Count++){
//		ReadBuffer[Count] = SpiPs_RecvByte(
//				SpiInstance.Config.BaseAddress);
//	}
//
//}

//void SpiPs_Send(u8 *SendBuffer, int ByteCount)
//{
//	u32 StatusReg;
//	int TransCount = 0;
//
//	/*
//	 * Fill the TXFIFO with as many bytes as it will take (or as
//	 * many as we have to send).
//	 */
//	while ((ByteCount > 0) && (TransCount < XSPIPS_FIFO_DEPTH)) //XSPIPS_FIFO_DEPTH=128
//	{
//		SpiPs_SendByte(SpiInstance.Config.BaseAddress,*SendBuffer);
//		//0x1CU  /**< Data Transmit Register */
//		SendBuffer++;
//		++TransCount;
//		ByteCount--;
//	}
//
//	/*
//	 * Wait for the transfer to finish by polling Tx fifo status.
//	 */
//	do {
//		StatusReg = XSpiPs_ReadReg(
//				SpiInstance.Config.BaseAddress,
//					XSPIPS_SR_OFFSET);
//	} while ((StatusReg & XSPIPS_IXR_TXOW_MASK) == 0);
//
//}


int32_t spi_write32(spi_device *spi, uint32_t val) {
	uint8_t buf[4];
	int32_t ret;
	uint32_t cmd = val;

	buf[0] = cmd >> 24;
	buf[1] = cmd >> 16;
	buf[2] = cmd >> 8;
	buf[3] = cmd & 0xFF;

	ret = spi_write_and_read(spi, buf, 4);
	return ret;
}

int32_t spi_write24(spi_device *spi, uint32_t val) {
	uint8_t buf[2];
	int32_t ret;
	uint32_t cmd = val;

	buf[0] = cmd >> 16;
	buf[1] = cmd >> 8;
	buf[2] = cmd & 0xFF;

	ret = spi_write_and_read(spi, buf, 3);
	return ret;
}

int32_t ad9520_spi_readm(spi_device *spi, uint32_t reg,
		uint8_t *rbuf)
{
	uint8_t buf[3];
	int32_t ret;
	uint16_t cmd;

	cmd = 0x8000 | (reg & 0x7FF);
	buf[0] = cmd >> 8;
	buf[1] = cmd & 0xFF;
	buf[2] = 0;
//	buf[3] = 0;
	ret = spi_write_and_read(spi, buf, 3);
	rbuf[0]=buf[2];
	rbuf[1]=buf[3];
	return ret;
}

int32_t spi_read24(spi_device *spi, uint32_t reg) {
	uint8_t buf[2];
	int32_t ret;

	ret = ad9520_spi_readm(spi, reg, buf);
	if (ret < 0)
		return ret;
	return (uint8_t)buf[0];
}


int32_t lmk04828_init(spi_device *spi) {
	int ret;
	int i;


	uint8_t val;
//	while(1)
//	{
//		spi_write24(spi, 0x000090);
//
//		spi_write24(spi, 0x000010);///gai spi 4 line
//		spi_write24(spi, 0x016E3B);
//		mdelay(200);
//
//		val = spi_read24(spi, 3);
//		print("Hello World\n\r");
//	}
	//配置数据共24位，
	//[23]为读写位，控制此次操作读写使用，0为写，1为读。
	//[22:21] 为W1和W0使用，此两位为保留位，无实际作用，直接写0即可。
	//[20:8]为地址位，用于写入此次操作寄存器的地址。
	//[7:0]为数据位，用于写入对当前寄存器的控制值
	//04828 0x03地址为ID_DEVICE_TYPE  6  PLL product device type.


//	ret = spi_write24(spi, lmk04828_init_data[0]);
	sleep(0.3);
	for (i = 0; i < ARRAY_SIZE(lmk04828_init_data); i++) {
		ret = spi_write24(spi, lmk04828_init_data[i]);
//		mdelay(10);
		sleep(0.01);
	}
	printf("rf:%d,total register number=%d\n", spi->device_id+1, i);
    val = spi_read24(spi, 6);
	printf("rf:%d,lmk04828_reg[6]=%x\n", spi->device_id+1, val);
	return ret;
}

int32_t lmk04828_update_sysref_pulse(spi_device *spi) {
	int ret;
	ret = spi_write24(spi, 0x0144FF);
	ret = spi_write24(spi, 0x014352);
	ret = spi_write24(spi, 0x013902);
	return ret;
}

int32_t lmk04828_set_sysref_shots(spi_device *spi, uint32_t mode) {
	int ret;
	ret = spi_write24(spi, 0x013E00 | (mode & 0x3));
	return ret;
}


int32_t spi_init(uint16_t device_id, XSpiPs *spi_instance)
{
	#ifdef _XPARAMETERS_PS_H_
	spi_config = XSpiPs_LookupConfig(device_id);
	if (spi_config == NULL)
		return -1;

	if (XSpiPs_CfgInitialize(spi_instance, spi_config, spi_config->BaseAddress) != 0)
		return -1;
	#endif
	return 0;
}




#define GPIO_DEVICE_ID  	XPAR_XGPIOPS_0_DEVICE_ID



XGpioPs_Config	*gpio_config;
XGpioPs			gpio_instance;
static XSpiPs_Config 	*spi_config;
#define IO_OUTPUT           1
#define IO_INPUT            0

/***************************************************************************//**
 * @brief gpio_set_value
 *******************************************************************************/
int32_t gpio_set_value(uint8_t gpio, uint8_t value)
{
	XGpioPs_WritePin(&gpio_instance, gpio, value);

	return 0;
}

/***************************************************************************//**
 * @brief gpio_init
 *******************************************************************************/
int32_t gpio_init(uint16_t device_id)
{
	gpio_config = XGpioPs_LookupConfig(device_id);
	XGpioPs_CfgInitialize(&gpio_instance, gpio_config, gpio_config->BaseAddr);

	 XGpioPs_SetDirectionPin(&gpio_instance,LMK_REF_SELECT0, IO_OUTPUT);
	 XGpioPs_SetDirectionPin(&gpio_instance,LMK_REF_SELECT1, IO_OUTPUT);
	 XGpioPs_SetDirectionPin(&gpio_instance,LMK_RESET, IO_OUTPUT);
	 XGpioPs_SetDirectionPin(&gpio_instance,LMK_SYNC, IO_OUTPUT);
//	 XGpioPs_SetDirectionPin(&gpio_instance,LMK_STATUS0, IO_INPUT);
	 XGpioPs_SetOutputEnablePin(&gpio_instance,LMK_REF_SELECT0, 1);
	 XGpioPs_SetOutputEnablePin(&gpio_instance,LMK_REF_SELECT1, 1);
	 XGpioPs_SetOutputEnablePin(&gpio_instance,LMK_RESET, 1);
	 XGpioPs_SetOutputEnablePin(&gpio_instance,LMK_SYNC, 1);
	 gpio_set_value(LMK_RESET, 1);
	 gpio_set_value(LMK_SYNC, 0);

	return 0;
}




int32_t platform_init(void)
{

	gpio_init(GPIO_DEVICE_ID);
//	gpio_platform_init();
	spi_init(XPAR_PSU_SPI_0_DEVICE_ID, &spi_instance_id0);
	spi_init(XPAR_PSU_SPI_1_DEVICE_ID, &spi_instance_id1);


	return 0;
}
