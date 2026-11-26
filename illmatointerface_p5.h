#ifndef ilmattointerface_p5
#define ilmattointerface_p5

#include "HAL.h"


//this is teh firmware side api that runs on th eactual illmato
//it recieves commands from th epython api and then calles th ehardware functions

class IlMattoInterface
{
private:

    PWMOutput output; //controls pwm output pin
    ADCin analIn;     //reads analogue voltage
    serial UART;      //uart comunication

    float kp; //pid values stored
    float ki;
    float kd;

public:

    //setup method

    IlMattoInterface();//communacation methods

    void processCommand();

    //pwm methods

    void setPWM(uint8_t pwm);//adc methods

    uint8_t readADC(); //high level voltage methods

    void setVoltage(float voltage);

    float readVoltage();

    //pid methods for task 3.3

    void setPID(
        float kp,
        float ki,
        float kd
    );

    void getPID(
        float& kp,
        float& ki,
        float& kd
    );
};

#endif