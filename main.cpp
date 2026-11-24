#include "HAL.h"
#include "PID.h"

int main()
{
    serial UART;
    PWMOutput output;
    ADCin analIn;
    PID PIDcontrol(1, 0, 0);

    UART.begin();
    output.begin();
    analIn.begin();

    TCCR1A = 0;
    TCCR1B = 0;
    TCNT1 = 0;
    TCCR1B = _BV(CS11);

    uint8_t setPoint = 0;
    uint16_t previousTick = TCNT1;
    const uint16_t controlPeriodTicks = (uint16_t)(F_CPU / 8000UL);

    while (true)
    {
        const uint16_t currentTick = TCNT1;
        const uint16_t elapsedTicks = currentTick - previousTick;
        if (elapsedTicks < controlPeriodTicks)
            continue;

        previousTick = currentTick;

        if (UCSR0A & _BV(RXC0))
            setPoint = UART.rx();

        const uint8_t measure = analIn.read();
        const float dT = (float)elapsedTicks * 8.0f / (float)F_CPU;
        output.update(PIDcontrol.update(setPoint, measure, dT));
    }
}
