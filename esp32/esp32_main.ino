/**
 * esp32_main.ino — ESP32-S3 辅助控制单元主程序
 *
 * 功能:
 *   1) 多传感器数据采集 (温湿度/光照/超声波/红外测速)
 *   2) 阿里云 IoT 数据上传 (每 500ms)
 *   3) 串口 JSON 转发给树莓派
 *   4) 安全预警 + 外设控制 (蜂鸣器/MOS管LED)
 *   5) 接收 MQTT 下发的远程控制指令 (APP → 云 → ESP32)
 *
 * 依赖库 (Arduino IDE):
 *   - DHT sensor library by Adafruit
 *   - PubSubClient by Nick O'Leary
 *   - ArduinoJson by Benoit Blanchon
 */

#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include "DHT.h"

// ==================== 引脚定义 ====================
#define DHTPIN          13
#define DHTTYPE         DHT11
#define TRIG_PIN        16    // PB1 映射 -> GPIO16
#define ECHO_PIN        17    // PB0 映射 -> GPIO17
#define IR_AO_PIN       34    // 红外模拟输出 (ADC)
#define LIGHT_AO_PIN    35    // 光照模拟输出 (ADC)
#define BEEP_PIN        25    // 蜂鸣器控制 (PA7 映射 -> GPIO25)
#define MOS_LED_PIN     14    // MOS 管 → LED 大灯

// ==================== 传感器对象 ====================
DHT dht(DHTPIN, DHTTYPE);

// ==================== 传感器数据 ====================
float temperature = 0, humidity = 0;
int   lightValue  = 0;   // 0~100 归一化
int   distance    = 0;   // cm
int   speed_kmh   = 0;   // km/h (由红外脉冲间隔换算)
int   beepStatus  = 0;   // 0/1

// 红外测速相关
volatile unsigned long lastPulseTime = 0;
unsigned long pulseInterval = 0;

// ==================== WiFi & MQTT ====================
const char* ssid     = "你的WiFi_SSID";
const char* password = "你的WiFi_Password";
const char* mqtt_server = "你的阿里云IoT_接入点";  // 形如 xxx.iot.cn-shanghai.aliyuncs.com
const int   mqtt_port   = 1883;

// MQTT Topic（按阿里云三元组拼接）
const char* pub_topic = "/sys/ProductKey/DeviceName/thing/event/property/post";
const char* sub_topic = "/sys/ProductKey/DeviceName/thing/service/property/set";

WiFiClient espClient;
PubSubClient client(espClient);

// ==================== 定时器 ====================
unsigned long lastUpload = 0;
const unsigned long UPLOAD_INTERVAL = 500;  // 500ms

// ==================== 函数声明 ====================
void setupWiFi();
void reconnect();
void mqttCallback(char* topic, byte* payload, unsigned int length);
void uploadToAliyun();
void triggerAlarm(bool on);
void readSensors();
void sendToPi();

// ====================================================
//  IRAM_ATTR 中断：红外脉冲触发测速
// ====================================================
void IRAM_ATTR onIrq() {
    unsigned long now = micros();
    pulseInterval = now - lastPulseTime;
    lastPulseTime = now;
}

// ====================================================
//  SETUP
// ====================================================
void setup() {
    Serial.begin(115200);
    dht.begin();

    pinMode(BEEP_PIN, OUTPUT);
    pinMode(MOS_LED_PIN, OUTPUT);
    digitalWrite(BEEP_PIN, LOW);
    digitalWrite(MOS_LED_PIN, LOW);

    // 红外测速：外部中断（下降沿触发代表经过一个栅格）
    attachInterrupt(digitalPinToInterrupt(IR_AO_PIN), onIrq, FALLING);

    setupWiFi();
    client.setServer(mqtt_server, mqtt_port);
    client.setCallback(mqttCallback);
}

// ====================================================
//  LOOP
// ====================================================
void loop() {
    if (!client.connected()) reconnect();
    client.loop();

    readSensors();   // 采集
    sendToPi();      // 串口转发给树莓派

    // 阿里云上传 (每 500ms)
    if (millis() - lastUpload > UPLOAD_INTERVAL) {
        uploadToAliyun();
        lastUpload = millis();
    }

    // 安全预警逻辑
    if ((distance > 0 && distance < 10) || temperature > 50) {
        triggerAlarm(true);
    } else {
        triggerAlarm(false);
    }

    // 光照自动控制车灯
    if (lightValue < 20) {
        digitalWrite(MOS_LED_PIN, HIGH);   // 光线暗 → 开灯
    } else {
        digitalWrite(MOS_LED_PIN, LOW);
    }

    delay(50);
}

// ====================================================
//  传感器采集
// ====================================================
void readSensors() {
    // 温湿度 (带滑动均值滤波)
    static float tempSum = 0, humSum = 0;
    static int count = 0;
    tempSum += dht.readTemperature();
    humSum   += dht.readHumidity();
    count++;
    if (count >= 4) {
        temperature = tempSum / count;
        humidity    = humSum / count;
        tempSum = humSum = 0;
        count = 0;
    }

    // 光照：ADC 12bit -> 0~100
    int raw = analogRead(LIGHT_AO_PIN);
    lightValue = map(raw, 0, 4095, 0, 100);

    // 超声波测距 (HC-SR04)
    digitalWrite(TRIG_PIN, LOW);
    delayMicroseconds(2);
    digitalWrite(TRIG_PIN, HIGH);
    delayMicroseconds(10);
    digitalWrite(TRIG_PIN, LOW);
    long duration = pulseIn(ECHO_PIN, HIGH, 30000);  // 30ms 超时
    distance = duration * 0.034 / 2;                  // cm

    // 红外测速：由中断脉冲间隔换算 (假设轮径 0.66m, 单栅格)
    if (pulseInterval > 0 && pulseInterval < 2000000) {
        speed_kmh = (0.66 / (pulseInterval / 1000000.0)) * 3.6;
    }
}

// ====================================================
//  串口转发给树莓派 (JSON)
// ====================================================
void sendToPi() {
    StaticJsonDocument<256> doc;
    doc["temp"]    = round(temperature * 10) / 10;
    doc["hum"]     = round(humidity);
    doc["light"]   = lightValue;
    doc["dist"]    = distance;
    doc["speed"]   = speed_kmh;
    doc["warning"] = beepStatus;
    serializeJson(doc, Serial);
    Serial.println();   // 换行作为帧分隔
}

// ====================================================
//  阿里云上传
// ====================================================
void uploadToAliyun() {
    StaticJsonDocument<512> payload;
    payload["id"]       = millis();
    payload["version"]  = "1.0";
    payload["sys"]["ack"] = 0;
    JsonObject params = payload.createNestedObject("params");
    params["temp"]      = round(temperature * 10) / 10;
    params["humidity"]  = round(humidity);
    params["light"]     = lightValue;
    params["Distances"] = distance;
    params["speed"]     = speed_kmh;
    params["Warningc"]  = beepStatus;

    char buf[512];
    serializeJson(payload, buf);
    client.publish(pub_topic, buf);
}

// ====================================================
//  声光报警
// ====================================================
void triggerAlarm(bool on) {
    if (on && beepStatus == 0) {
        beepStatus = 1;
        digitalWrite(BEEP_PIN, HIGH);   // 有源蜂鸣器：高电平发声
    } else if (!on && beepStatus == 1) {
        beepStatus = 0;
        digitalWrite(BEEP_PIN, LOW);
    }
}

// ====================================================
//  MQTT 回调：处理 APP 下发指令
//   示例 payload: {"cmd": "light", "val": 1}
// ====================================================
void mqttCallback(char* topic, byte* payload, unsigned int length) {
    StaticJsonDocument<200> doc;
    DeserializationError err = deserializeJson(doc, payload, length);
    if (err) return;

    const char* cmd = doc["cmd"];
    int val = doc["val"] | 0;

    if (strcmp(cmd, "light") == 0) {
        digitalWrite(MOS_LED_PIN, val ? HIGH : LOW);
    } else if (strcmp(cmd, "beep") == 0) {
        digitalWrite(BEEP_PIN, val ? HIGH : LOW);
    }
}

// ====================================================
//  WiFi & MQTT 连接
// ====================================================
void setupWiFi() {
    WiFi.begin(ssid, password);
    while (WiFi.status() != WL_CONNECTED) delay(500);
}

void reconnect() {
    while (!client.connected()) {
        // 阿里云需按三元组生成 username/password，此处简化
        if (client.connect("ESP32Client")) {
            client.subscribe(sub_topic);
        } else {
            delay(5000);
        }
    }
}
