#include "illmatointerface_p5.h"

//constructor sets everythign to defaults

IlMattoInterface::IlMattoInterface()
{
    kp = 0;
    ki = 0;
    kd = 0;
}

//this is where incoming commands from python get handeled
//can be extended later once final protocol is known

void IlMattoInterface::processCommand()
{
    //placeholder

    uint8_t dutyCycle = UART.rx();

    output.update(dutyCycle);

    uint8_t measure = analIn.read();

    UART.tx(measure);
}

//raw pwm method

void IlMattoInterface::setPWM(uint8_t pwm)
{
    output.update(pwm);
}

//raw adc method

uint8_t IlMattoInterface::readADC()
{
    return analIn.read();
}

//high level voltage setter

void IlMattoInterface::setVoltage(float voltage)
{
    uint8_t pwm =
        (voltage / 5.0f) * 255.0f;

    setPWM(pwm);
}

//high level voltage reader

float IlMattoInterface::readVoltage()
{
    uint8_t adc = readADC();

    return
        (adc / 255.0f) * 5.0f;
}

//pid storage methods for 3.3

void IlMattoInterface::setPID(
    float kpValue,
    float kiValue,
    float kdValue
)
{
    kp = kpValue;
    ki = kiValue;
    kd = kdValue;
}

void IlMattoInterface::getPID(
    float& kpValue,
    float& kiValue,
    float& kdValue
)
{
    kpValue = kp;
    kiValue = ki;
    kdValue = kd;
}