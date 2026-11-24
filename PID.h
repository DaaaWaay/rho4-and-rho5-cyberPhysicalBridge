
#include <stdint.h>

class PID
{
private:
    float prevVal;
    float integral;
    uint8_t hasPrevVal;
    float kP;
    float kI;
    float kD;

public:
    PID(float kP, float kI, float kD)
    :prevVal(0)
    ,integral(0)
    ,hasPrevVal(0)
    ,kP(kP)
    ,kI(kI)
    ,kD(kD)
    {}
    ~PID()
    {}

    uint8_t update(uint8_t target, uint8_t value, float dT)
    {
        const float error = (float)target - (float)value;
        const float derivative = (hasPrevVal && dT > 0.0f)
            ? -((float)value - prevVal) / dT
            : 0.0f;
        const float previousIntegral = integral;
        float candidateIntegral = integral;

        if (kI != 0.0f && dT > 0.0f)
            candidateIntegral += error * dT;

        prevVal = value;
        hasPrevVal = 1;

        float output = kP * error + kI * candidateIntegral + kD * derivative;
        const float integralChange = kI * (candidateIntegral - previousIntegral);

        if ((output > 255.0f && integralChange > 0.0f) ||
            (output < 0.0f && integralChange < 0.0f))
        {
            candidateIntegral = previousIntegral;
            output = kP * error + kI * candidateIntegral + kD * derivative;
        }
        else
        {
            integral = candidateIntegral;
        }

        if (output > 255.0f) output = 255.0f;
        if (output < 0.0f) output = 0.0f;
        return (uint8_t)output;
    }
};


