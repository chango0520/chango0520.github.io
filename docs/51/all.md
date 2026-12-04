# 51竞赛代码汇总

按照比赛编写顺序

## 关键字含义

sbit 引脚别名

code 放入flash快速访问

## 定时器/计数器的相关寄存器/位含义

AUXR（Auiliary Register）辅助寄存器，设置1T或者12T

TMOD（Timer Mode）设置定时器还是计数器模式

TH0/TL0 &TH1/TL1（Timer High/TImer Low）计数储存，各八位



TF0（Timer Overflow）溢出标志位

TR0（Timer Run）运行控制位

EA 总中断的开关

ET0/ET1 定时器0/1开启中断的开关



## 初始化

1.选择**STC15K60S2**系列，不需要那个setup文件

2.创建**main**框架，导入头文件，写**外设开启**函数

```c
#define Y4C(x){P0 = x; P2 = P2 & 0x1f | 0x80; P2 &= 0x1f;}
.....
```



3.同理创建**init**框架，写**定时器初始化**和**系统初始化**函数

```c
void Timer1_Init(void)		//1毫秒@12.000MHz
{
	......
	ET1 = 1;				//添加此句，使能够执行中断函数
}

void System_Init()
{
	Y4C(0xff);	 //LED低电平选中
	Y5C(0x00);	//蜂鸣器继电器高电平选中
	Y6C(0xff);	//数码管位高电平选中
	Y7C(0xff);	//段选低电平选中
	Timer1_Init();
	//Timer0_Init();
	EA = 1;  //开启总中断
}	
```



## 数码管相关

1.**init**内编写**nixie_show()**  ， 实现数码管的动态显示，其次还有**显示数据和缓冲**

先把所有段熄灭，根据com选择依次选择位，再显示com对应的buf内容，更新com

```c
//其中是1-9
code unsigned char Seg_Table[] = {0xc0, 0xf9, 0xa4, 0xb0, 0x99, 0x92, 0x82, 0xf8, 
								0x80, 0x90, 0x88, 0x83, 0xc6, 0xa1, 0x86, 0x8e };
//显示缓冲
unsigned char Nixie_Value[] = {0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff};
void Nixie_Show()
{
	static unsigned char com; 
	Y7C(0xff); //先全部不显示
	Y6C(0x01 << com); //选中一位
	Y7C(Nixie_Value[com]); //显示内容
	if(++com == 8) com = 0;
}
```

2.**main**内创建**中断**函数和**nixie_task()**，（cnt_nixie记得要赋初值）

```c
void Timer1_Isr(void) interrupt 3
{
    Nixie_Show();//例如1ms调用一次数码管显示函数
    if(cnt_nixie < 100) cnt_nixie++; //100ms调用一次nixie_task函数
}
```

```c
void Nixie_Proc()
{
	if(cnt_nixie < 100) return; //未计满不执行函数
	cnt_nixie = 0; //执行即清零
	
	memset(Nixie_Value, 0xff, 8); //清除之前的显示内容，防止干扰
	if(flag_ui ==0){
		Nixie_Value[0] = 0x86;
		Nixie_Value[5] = 0xbf;
		Nixie_Value[3] = Seg_Table[Temperature / 10];
		Nixie_Value[4] = Seg_Table[Temperature % 10];
	}
}

```



## 按键

### 独立按键

似乎也可以用矩阵键盘的

常规写法如下：
```c
void key_task(){
    if(P32 == 0){
        Delay_ms(50);
        if(P32 == 0){ //延迟一会儿在判断，消抖
            //执行命令
            while(P32 ==0); //防止一直按住
            //执行命令
            Delay_ms(50);
        }
    }
}
```



### 矩阵键盘

1.先在**init**内编写**key_scan()**实现键盘**按列**（col）扫描，

拉高P3（行引脚全在后四位），拉低第一列，temp记录P3，拉低第二列，temp记录原temp左移四位合并上新的P3后四位，根据temp的值取反（因为低电平的才是按下的按键）依次是4-7和8-11，给真正的v赋值返回

```c
unsigned char Key_Scan()
{
	unsigned char key_temp;
	unsigned char key_value;
	
	P3 |= 0x0f; //先把行全部拉高
	P44 = 0; P42 = 1; //拉低第一列
	key_temp = P3; //获取第一列按下的
	P44 = 1; P42 = 0;  //同理拉低第二列
	key_temp = (key_temp << 4) | (P3 & 0x0f); //合并两次获取的数据为8位（两列四行）
	
	switch(~key_temp) //取反更明显
	{
		case 0x80: key_value = 4; break; //根据图，S4是1列4行
		case 0x40: key_value = 5; break;
		case 0x08: key_value = 8; break;
		case 0x04: key_value = 9; break; 
		default:key_value = 0; break; //若一开始未赋值，此处切记赋值
	}
	return key_value; //返回按下的按键进行消抖/长短按处理
}
```

2.和数码管相同，**main**内创建**中断**函数内的**计时变量**和**key_task()**

```c
if(cnt_led < 70) cnt_led++; //具体数值似乎按照实际来
```

**up用于实现长按**，即松手才算·

```c
void Key_Proc()
{
	static unsigned char key_old = 0;
	unsigned char key_up,key_down,key_temp;
	if(cnt_key < 50) return;
	cnt_key = 0;
	
	key_temp = Key_Scan();
	key_down = key_temp & (key_temp ^ key_old); //这一刻才按下，即下降沿
	key_up   = ~key_temp & (key_temp ^ key_old); //这一刻松手了，即上升沿
	key_old = key_temp; //上一刻
	
	if(key_down)
	{
		switch(key_down)
		{
			case 9:
				if(flag_ui == 1) flag_9 = 1;
			break;
		}
	}
	
	if(key_up)
	{
		switch(key_up)
		{
			case 9:
				if(temp_para > 0) temp_para--;
				if(cnt_2s >= 2000) {......}
				cnt_2s = 0;
			break;
		}
	}
}
```



# 以下外设都记得要在main.h

## 并且还要设置cnt_task定期采集才行





## DS1302（8e+bcd转换）

1. 读写RTC函数

   先把0x00写保护0x8e打开，根据时分秒顺序，/10*16+%10写入temp，0x80开启写保护

   读取对应时分秒/16*10+%16进行读取即可

```c
unsigned char Time[3] = {12, 50,00}; 

void W_Ds1302(unsigned char *Time)
{
	unsigned char temp;
	Write_Ds1302_Byte(0x8e, 0x00);  //开启写保护
	temp = Time[0] / 10 * 16 + Time[0] % 10;
	Write_Ds1302_Byte(0x84, temp); //时
	temp = Time[1] / 10 * 16 + Time[1] % 10;
	Write_Ds1302_Byte(0x82, temp); //分
	temp = Time[2] / 10 * 16 + Time[2] % 10;
	Write_Ds1302_Byte(0x80, temp); //秒
	Write_Ds1302_Byte(0x8e, 0x80); //关闭写保护
}

void R_Ds1302(unsigned char *Time)
{
	unsigned char temp;
	temp = Read_Ds1302_Byte(0x85); //时
	Time[0] = temp / 16 * 10 + temp % 16;
	temp = Read_Ds1302_Byte(0x83); //分
	Time[1] = temp / 16 * 10 + temp % 16;
	temp = Read_Ds1302_Byte(0x81); //秒
	Time[2] = temp / 16 * 10 + temp % 16;
}
```

2. 创建驱动头文件

```c
#include "main.h"
sbit SDA = P2^3;
sbit SCK = P1^7;
sbit RST = P1^3;

extern unsigned char Time[3];
void W_Ds1302(unsigned char *Time);
void R_Ds1302(unsigned char *Time);
```

3. 在数码管显示之前先读取时间，在main内while循环前先写入初始时间



## DS18b20（cc44be+*0.0625)

测温的，导入onewire文件，编写头文件和上同理

1.编写读取温度函数

初始化芯片，0xcc跳过rom，0x44开启温度转换，再次初始化跳过rom，操作0xbe的温度寄存器，此处的温度是高五位和低三位，需要左移

```c
void Delay_ms(unsigned int cnt)	//@12.000MHz
{
	while(cnt--)
	{
		unsigned char data i, j;

		i = 12;
		j = 169;
		do
		{
			while (--j);
		} while (--i);
	}
}

float Read_Temp()
{
	unsigned char H, L;
	float Temperature;
	
	init_ds18b20();
	Write_DS18B20(0xcc); //跳过rom
	Write_DS18B20(0x44); //开启温度转换
	//Delay_ms(750);
	
	init_ds18b20();
	Write_DS18B20(0xcc); //同样跳过rom
	Write_DS18B20(0xbe); //操作寄存器
	
	L = Read_DS18B20(); 
	H = Read_DS18B20(); 
	Temperature = ((H << 8) | L) * 0.0625; //合并 ，要*0.0625就是/16因为这里是有多少个0.0625来测的
	return Temperature;
}

```

2.编写头文件

```c
#include "main.h"

sbit DQ = P1^4;

float Read_Temp();
void Delay_ms(unsigned int cnt);
```

3.main中使用

```c
unsigned char Temperature = (unsigned char)Read_Temp();
```



## PCF8591 (90+*100/51)

测量光照，导入iic驱动

1.编写

启动，打开写保护0x90等待，打开地址等待，启动，0x91读取等待，读取发1告诉够了，停止，处理数据（8位表示5v，也就是占的份数除以255再乘以5，但是有小数不好处理，因此放大100倍）

```c
float PCF8591_ADC(unsigned char addr)
{
	float temp;
	I2CStart();
	I2CSendByte(0x90); //0是写
	I2CWaitAck();
	I2CSendByte(addr);
	I2CWaitAck();
	
	I2CStart();
	I2CSendByte(0x91); //1是读
	I2CWaitAck();
	temp = I2CReceiveByte();
	I2CSendAck(1); //告诉芯片读够了
	I2CStop();
	temp = temp * 100 / 51; // temp/255*5*100=temp*100/51
	return temp;
}
```

2.

```c
#include "main.h"

sbit scl = P2^0;
sbit sda = P2^1;
float PCF8591_ADC(unsigned char addr);
```

3.根据原理图，0x01是光敏电阻，0x03是Rb2

```c
unsigned char light = (unsigned char)PCF8591_ADC(0x01); 
```



DAC代码(9041dat)

```c
void Da_Write(unsigned char dat)
{
	I2CStart();
	I2CSendByte(0x90);
	I2CWaitAck();
    
	I2CSendByte(0x41);
	I2CWaitAck();
    
	I2CSendByte(dat);
	I2CWaitAck();
	I2CStop();
}
```



```c
if(Err_flag == 1)
    Da_Output = 0;
else if(Freq <= 500)
    Da_Output = 1;
else if(Freq >= Par_Chaoxian)
    Da_Output = 5;
else
    Da_Output = (float)(4*Freq+Par_Chaoxian-2500)/(float)(Par_Chaoxian-500);

Da_Write(Da_Output*51);
```





## NE555

1.修改定时器0为计数器模式（TMOD修改为|=0x04，TH0=TL0=0）

```c
void Timer0_Init(void)  //若是需要ne555则是计数器模式
{
	AUXR &= 0x7F;   // 定时器时钟12T模式
	TMOD |= 0x04;   // 设置为计数器模式
	TL0 = TH0 = 0;  // 计数清零，计数脉冲个数
	TR0 = 1;        // 开始计数
	TF0 = 0;	
}
```

2.在中断函数内编写采集逻辑

达到1000ms采集一次，先清零计数cnt_ne555，停掉TR0,接受TH0和TL0数据（共十六位，所以TH0左移8位），二者置零，打开TR0再次开始计数

```c
if(++cnt_ne555 == 1000) //1秒采集一次
{
    cnt_ne555 = 0;
    TR0 = 0; //停止计数
    data_NE = (TH0 << 8) | TL0; 组成一个16位数据
    TH0 = TL0 = 0; //归零，重新计数
    TR0 = 1; //开始计数
}
```

3.换算为湿度

公式为：湿度=2*ne555的频率/45+ 10/9

```c
ne555_f = (unsigned int)(2 * data_NE / 45  + 10 / 9);
```



## 超声波

测距离变化的，需要先接好串口引脚

1.在init内写超声波测距函数

```c
unsigned int csb_collect(){
	unsigned int distance;
	unsigned char num = 10;
	
	TR0 = 0;
	TH0 = 0xff;
	TL0 = 0xf4; //设置初值，实现发送 40kHz的超声波
	TR0 = 1;
	
	while(num--)
	{
		while(!TF0);
		TF0 = 0;
		Tx ^= 1; //取反发射引脚 （产生方波）
	}
	
	TR0 = 0; //停止计数
	TH0 = 0; //计数清零
	TL0 = 0;
	TR0 = 1;
	
	while(Rx && !TF0);
	TR0 = 0;
	
	if(TF0) //如果计数器跑满还没收到回波
	{
		distance = 999; //设置一个错误数值
		TF0 = 0;
	}
	else
	{
		distance = ((TH0<<8)|TL0) * 0.017; //dist = t*340/2 ， 340m/s == 0.034cm/us
	}
	
	return distance;
	
}
```

2.采集函数内使用

```c
dist = csb_collect();
```



## 串口

这是定时器2，串口1，12T，8位数据的串口初始函数，随系统初始化而初始

```c
void UartInit(void)		//9600bps@12.000MHz
{
	SCON = 0x50;		//8位数据,可变波特率
	//PCON &= 0x3F;   //这一位系统初始自动配好，可写可不写
	AUXR |= 0x01;		//串口1选择定时器2为波特率发生器
	AUXR &= 0xFB;		//定时器2时钟为Fosc/12,即12T
	T2L = 0xE6;			//设定定时初值
	T2H = 0xFF;			//设定定时初值
	AUXR |= 0x10;		//启动定时器2
    //以上为软件直接生成
	ES = 1; 			//串口接受中断
}
```



```c
/*发送数据函数（这里的发送数据是指单片机向电脑发送数据，电脑向单片机发送数据的方法只有调试助手里面的发送缓冲窗口）*/
void UartSend_String(unsigned char* arr)
{
	while(*arr != '\0')//直到字符串的最后一位
	{
		//值得注意的是SBUF其实有两个，他们用着相同的名称但是拥有不同的物理地址，当位于等号左边时，相当于把数据给SBUF发送就会调用写SBUF
		//而位于等号右边的时候，相当于把SBUF里面的数据读取出来，就会调用读SBUF
		SBUF = *arr++;
		while(TI == 0);//一个字符8位，软件等待硬件执行完毕
		TI = 0;
	}
}

void UartInterrupt(void) interrupt 4 //接受中断处理
{
	if(RI){//检测串口1接收中断
		rec_arr[index++] = SBUF;
		RI = 0; //清除串口1接收中断请求位
	}
}

void UartProc(void)
{
	if(receive_count < 100) 
		return;
	receive_count = 0;
	
	UartSend_String(rec_arr);//一般情况下可以不写这一步，这里写的原因是在电脑向单片机发送了数据之后我再将此数据有单片机向电脑发送回来，就可以在调试助手的接收缓冲区看到数据，方便判断单片机是否接收到了数据
	if(!strcmp(rec_arr,"cola"))
	{
		status_led ^= 0X01;
	}
	
	index = 0;
	memset(rec_arr,0,20);
}

void Timer0Interrupt() interrupt 1 {
    ++receive_count;
}
```



## AT24C02

实现eeporm的芯片，掉电数据不丢失



```c
/*发送数据函数*/
void WriteData(unsigned char address,unsigned char dat)
{
		I2C_Start();
		I2C_SendByte(0xA0); //发送器件地址(写模式)
		I2C_ReceiveAck(); //等待应答
		I2C_SendByte(address); //发送eeporm存储地址
		I2C_ReceiveAck();
    
		I2C_SendByte(dat); //发送数据
		I2C_ReceiveAck();
		I2C_Stop();
}


 
/*读取数据函数*/
unsigned char ReadData(unsigned char address)
{
		unsigned char mid = 0;
		I2C_Start();
		I2C_SendByte(0xA0);
		I2C_ReceiveAck();
		I2C_SendByte(address);
		I2C_ReceiveAck();
	
		I2C_Start();
		I2C_SendByte(0xA1); //发送器件地址(读模式)
		I2C_ReceiveAck();
	
		mid = I2C_RecieveByte();
		I2C_SendAck(1);
		I2C_Stop();
	
		return mid;
}
```

在main内直接使用

```c
WriteData(0x00,0x05);//向EEPROM地址0写入数据5
Delay(5);
WriteData(0x01,0x06);//向EEPROM地址1写入数据6
```



# 补充问题

## 按键

1. NE555的使用（P34）会屏蔽第四列

2. 串口使用（P30，P31）会屏蔽第一二行

3. 按键的妙用

   

## PCA

测量NE555的频率

```c
void PCA_Init(){
    P_SW1 &= 0xcf;
    P_SW1 |= 0x10;
    CMOD = 0x06;
    CR = 1;
    CL = 0;
    CH = 0;
    CF = 0;
}
```

在中断函数内测量的代码和定时器0的一样



##  DS18B20

如何采集负温度

采用int temp;接受温度

```c
float Collect_Temperature()
{
    float T;
    unsigned char TMSB,TLSB;
    unsigned int temp;
    bit negative=0;
    
    init_ds18b20();
    Write_DS18B20(0xcc);
    Write_DS18B20(0x44);
    
    init_ds18b20();
    Write_DS18B20(0xcc);
    Write_DS18B20(0xbe);
    
    TLSB=Read_DS18B20();
    TMSB=Read_DS18B20();
    
    temp=(TMSB<<8)|TLSB;
    if(TMSB&0xf8) //前五位全是符号位和其复制
    {
        temp=~temp+1;
        negative=1;
    }
    T=temp*0.0625;
    if(negative==1)
        T=-T;
    return T;
}
```



## DS1302

1. 12小时和24小时的切换（在0x84

```c
hour_reg = 0xA0 | DEC_to_BCD(hour_val);
Write_Ds1302_Byte(0x84, hour_reg);
```



2. 日期读取（同理

```c
void W_Ds1302_Date(unsigned char *Date)
{
    unsigned char temp;

    Write_Ds1302_Byte(0x8e, 0x00);  // 解除写保护

    // 写日（寄存器0x86）
    temp = DEC_to_BCD(Date[0]);
    Write_Ds1302_Byte(0x86, temp);

    // 写月（寄存器0x88）
    temp = DEC_to_BCD(Date[1]);
    Write_Ds1302_Byte(0x88, temp);

    // 写年（寄存器0x8C）
    temp = DEC_to_BCD(Date[2]);
    Write_Ds1302_Byte(0x8C, temp);

    Write_Ds1302_Byte(0x8e, 0x80);  // 设置写保护
}
```



## PWM



## 串口以及头文件函数



