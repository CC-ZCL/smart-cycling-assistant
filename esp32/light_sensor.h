#ifndef LIGHT_SENSOR_H
#define LIGHT_SENSOR_H

#include <Arduino.h>

/**
 * 光照传感器驱动 (光敏电阻，模拟量输出)
 * 通过 ADC 读取电压，归一化为 0~100 的光照强度值
 */
class LightSensor {
public:
    LightSensor(uint8_t adcPin, int adcMax = 4095) : _adcPin(adcPin), _adcMax(adcMax) {}

    void begin() {}

    /** 返回 0~100 归一化光照强度 */
    int readLight() {
        int raw = analogRead(_adcPin);
        // 限幅 + 归一化
        raw = constrain(raw, 0, _adcMax);
        int percent = map(raw, 0, _adcMax, 0, 100);
        // 滑动均值滤波
        _buf[_idx] = percent;
        _idx = (_idx + 1) % FILTER_SIZE;
        long sum = 0;
        for (int i = 0; i < FILTER_SIZE; i++) sum += _buf[i];
        return (int)(sum / FILTER_SIZE);
    }

    /** 是否处于低光环境 (自动灯光判定) */
    bool isLowLight(int threshold = 20) {
        return readLight() < threshold;
    }

private:
    uint8_t _adcPin;
    int _adcMax;
    static const int FILTER_SIZE = 8;
    int _buf[FILTER_SIZE] = {0};
    int _idx = 0;
};

#endif
