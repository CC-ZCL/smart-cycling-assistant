#ifndef INFRARED_H
#define INFRARED_H

#include <Arduino.h>

/**
 * 红外测速传感器 (FC-51) 驱动
 * 通过 ADC 读取模拟量，结合磁钢/遮光齿盘脉冲计数换算车速
 * 简化模型: 每转一圈产生固定脉冲数，依据脉冲间隔估算速度
 */
class InfraredSensor {
public:
    InfraredSensor(uint8_t adcPin, float wheelCircumferenceMeters = 2.1)
        : _adcPin(adcPin), _circumference(wheelCircumferenceMeters) {}

    void begin() {
        // ADC 在 ESP32 上默认可用，无需显式开启
    }

    /** 读取原始 ADC 值 (0~4095) */
    int readRaw() {
        return analogRead(_adcPin);
    }

    /**
     * 更新脉冲计数 (应在中断/主循环中调用)
     * 返回当前估算车速 km/h
     */
    float getSpeed() {
        // 基于脉冲间隔计算: speed = circumference / interval * 3.6
        if (_lastPulseUs == 0) return 0.0f;
        unsigned long now = micros();
        unsigned long interval = now - _lastPulseUs;
        if (interval > 2000000) return 0.0f;  // 2秒无脉冲视为静止
        float mps = _circumference / (interval / 1e6);
        return mps * 3.6f;  // m/s -> km/h
    }

    /** 触发一次脉冲 (接外部中断: attachInterrupt(digitalPinToInterrupt(pin), onPulse, RISING)) */
    void onPulse() {
        _lastPulseUs = micros();
    }

private:
    uint8_t _adcPin;
    float _circumference;       // 车轮周长 (米)
    volatile unsigned long _lastPulseUs = 0;
};

#endif
