#ifndef ULTRASONIC_H
#define ULTRASONIC_H

#include <Arduino.h>

class UltrasonicSensor {
public:
    UltrasonicSensor(uint8_t trig, uint8_t echo) : _trig(trig), _echo(echo) {}

    void begin() {
        pinMode(_trig, OUTPUT);
        pinMode(_echo, INPUT);
    }

    /**
     * 触发一次测距，返回厘米 (2~400cm)
     * 超出量程或失败返回 -1
     */
    int getDistanceCM() {
        digitalWrite(_trig, LOW);
        delayMicroseconds(2);
        digitalWrite(_trig, HIGH);
        delayMicroseconds(10);
        digitalWrite(_trig, LOW);

        long duration = pulseIn(_echo, HIGH, 30000);  // 30ms 超时
        if (duration == 0) return -1;

        // distance = (duration * 343m/s) / 2 / 10000 -> cm
        int cm = (int)(duration * 0.0343 / 2.0);
        // 滑动均值滤波
        _buf[_idx] = cm;
        _idx = (_idx + 1) % FILTER_SIZE;
        long sum = 0;
        for (int i = 0; i < FILTER_SIZE; i++) sum += _buf[i];
        return (int)(sum / FILTER_SIZE);
    }

private:
    uint8_t _trig, _echo;
    static const int FILTER_SIZE = 5;
    int _buf[FILTER_SIZE] = {0};
    int _idx = 0;
};

#endif
