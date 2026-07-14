/*
 * 第1步：OLED 点亮验证
 * 目标：验证 ESP32-C3 SuperMini + SSD1306 OLED 正常通信
 * 接线：OLED VCC→3.3V, GND→GND, SDA→GPIO4, SCL→GPIO5
 * 开发板：ESP32C3 Dev Module
 */

#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

// OLED 参数
#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_ADDR 0x3C    // SSD1306 默认 I2C 地址
#define SDA_PIN 4         // ESP32-C3 GPIO4
#define SCL_PIN 5         // ESP32-C3 GPIO5

Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1);

void setup() {
  // 初始化串口（115200 baud）
  Serial.begin(115200);
  delay(1000);  // 等待串口稳定
  Serial.println("\n=== ESP32-C3 SuperMini OLED Test ===");

  // 初始化 I2C
  Wire.begin(SDA_PIN, SCL_PIN);
  Serial.println("I2C 初始化: SDA=GPIO4, SCL=GPIO5");

  // 初始化 OLED
  if (!display.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR)) {
    Serial.println("❌ OLED 初始化失败！请检查接线。");
    while (1) {
      delay(1000);
    }
  }

  Serial.println("✅ OLED 初始化成功！");

  // === 绘制画面 ===
  display.clearDisplay();

  // 标题
  display.setTextSize(2);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(10, 5);
  display.println("ESP32-C3");

  // 分隔线
  display.drawLine(0, 28, 127, 28, SSD1306_WHITE);

  // 状态信息
  display.setTextSize(1);
  display.setCursor(15, 35);
  display.println("OLED OK!");

  display.setCursor(15, 48);
  display.println("GPIO4/5 I2C");

  display.display();
  Serial.println("画面已刷新，OLED 应显示文字。");
}

void loop() {
  // 静态显示，loop 中无需操作
}
