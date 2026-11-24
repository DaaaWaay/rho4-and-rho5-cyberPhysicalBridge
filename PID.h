
#include <stdint.h>
#include <avr/io.h>

class PID
{
private:
    float prevVal;
    float integral;
    float kP;
    float kI;
    float kD;
    float dT; 

public:
    PID(float kP, float kI, float kD, float dT)
    :kP(kP)
    ,kI(kI)
    ,kD(kD)
    ,dT(dT)
    ,prevVal(0)
    ,integral(0)
    {}
    ~PID()
    {}

    uint8_t update(uint8_t target, uint8_t value)
    {
        float error = target - value;
        float P = error * kP;
        float I = integral += error * dT;
        float D = -(value - prevVal) * dT;
        prevVal = value;
        uint8_t output = (P + I + D);
        if (output > 255) output = 255;
        if (output < 0)   output = 0;
        return (output);
    }
};


