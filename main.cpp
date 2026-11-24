#include "HAL.h"
#include "PID.h"

int main()
{
    serial UART;
    PWMOutput output;
    ADCin analIn;
    PID PIDcontrol(1, 0, 0, 0.0005);
    UART.begin();
    output.begin();
    analIn.begin();
    
    uint8_t setPoint = UART.rx();
        output.update(setPoint);

    while (true)
    {
        uint8_t measure = analIn.read();
        output.update(PIDcontrol.update(setPoint,measure));
        UART.tx(measure);
    }
    


}