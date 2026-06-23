#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <Keypad.h>
#include <RTClib.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

// ------------------- User configuration -------------------
const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";
const char* serverUrl = "http://192.168.1.XXX:8000";
const char* verifyTokenEndpoint = "/api/verify-token/";
const char* reportStatusEndpoint = "/api/report-status/";
const char* solarId = "YOUR_SOLAR_ID";

#define I2C_SDA 21
#define I2C_SCL 22
#define RELAY_PIN 18
// ------------------- End of configuration ----------------

LiquidCrystal_I2C lcd(0x27, 16, 2);
RTC_DS3231 rtc;

// Keypad setup (same as before)
const byte ROWS = 4, COLS = 4;
char keys[ROWS][COLS] = {{'1','2','3','A'},{'4','5','6','B'},{'7','8','9','C'},{'*','0','#','D'}};
byte rowPins[ROWS] = {13,12,14,27};
byte colPins[COLS] = {26,25,33,32};
Keypad keypad = Keypad(makeKeymap(keys), rowPins, colPins, ROWS, COLS);

String enteredToken, currentToken;
DateTime expiryTime;
bool powerActive = false, wifiConnected = false;
unsigned long lastStatusReport = 0;
const unsigned long STATUS_REPORT_INTERVAL = 30000;

void setup() {
  Serial.begin(115200);
  Wire.begin(I2C_SDA, I2C_SCL);
  pinMode(RELAY_PIN, OUTPUT);
  digitalWrite(RELAY_PIN, HIGH); // active‑LOW: OFF
  lcd.init(); lcd.backlight();
  if (!rtc.begin()) { lcd.print("RTC Error"); while(1); }
  if (rtc.lostPower()) rtc.adjust(DateTime(F(__DATE__), F(__TIME__)));
  connectToWiFi();
  lcd.clear(); lcd.print("PAYG SYSTEM"); delay(2000);
  lcd.clear(); lcd.print("Ready"); delay(1000); lcd.clear();
}

void connectToWiFi() {
  lcd.clear(); lcd.print("Connecting WiFi");
  WiFi.begin(ssid, password);
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(1000); lcd.setCursor(0,1); lcd.print("."); attempts++;
  }
  if (WiFi.status() == WL_CONNECTED) {
    wifiConnected = true;
    lcd.clear(); lcd.print("WiFi Connected"); delay(1000);
    Serial.println("Connected, IP: " + WiFi.localIP().toString());
  } else {
    wifiConnected = false;
    lcd.clear(); lcd.print("WiFi Failed"); delay(2000);
  }
}

int verifyTokenAndGetDuration(String token) {
  if (!wifiConnected) { connectToWiFi(); if (!wifiConnected) return 0; }
  HTTPClient http;
  String url = String(serverUrl) + String(verifyTokenEndpoint);
  http.begin(url);
  http.addHeader("Content-Type", "application/json");
  StaticJsonDocument<256> doc;
  doc["token"] = token;
  doc["solar_id"] = solarId;
  String jsonString;
  serializeJson(doc, jsonString);
  int httpCode = http.POST(jsonString);
  if (httpCode > 0) {
    String response = http.getString();
    Serial.println("Response: " + response);
    StaticJsonDocument<512> responseDoc;
    DeserializationError error = deserializeJson(responseDoc, response);
    if (!error) {
      bool success = responseDoc["success"] | false;
      if (success) {
        int duration = responseDoc["duration"] | 300;
        currentToken = token;
        http.end();
        return duration;
      }
    }
  } else {
    Serial.println("HTTP error: " + String(httpCode));
    wifiConnected = false;
  }
  http.end();
  return 0;
}

void reportStatusToServer(bool isActive, String token, int secondsRemaining) {
  if (!wifiConnected) return;
  HTTPClient http;
  String url = String(serverUrl) + String(reportStatusEndpoint);
  http.begin(url);
  http.addHeader("Content-Type", "application/json");
  StaticJsonDocument<256> doc;
  doc["solar_id"] = solarId;
  doc["status"] = isActive ? "active" : "inactive";
  doc["token"] = token;
  doc["seconds_remaining"] = secondsRemaining;
  doc["timestamp"] = rtc.now().unixtime();
  String jsonString;
  serializeJson(doc, jsonString);
  http.POST(jsonString);
  http.end();
}

void loop() {
  if (!powerActive) {
    lcd.setCursor(0,0); lcd.print("Enter Token    ");
    char key = keypad.getKey();
    if (key) {
      if (key == '#') {
        lcd.clear(); lcd.print("Verifying...");
        int duration = verifyTokenAndGetDuration(enteredToken);
        if (duration > 0) {
          expiryTime = rtc.now() + TimeSpan(0,0,duration/60,duration%60);
          digitalWrite(RELAY_PIN, LOW); // ON
          powerActive = true;
          lcd.clear(); lcd.print("Token Valid"); delay(1000); lcd.clear();
          reportStatusToServer(true, enteredToken, duration);
        } else {
          lcd.clear(); lcd.print("Invalid Token"); delay(1500); lcd.clear();
        }
        enteredToken = "";
      } else if (key == '*') {
        enteredToken = "";
        lcd.setCursor(0,1); lcd.print("                ");
      } else {
        enteredToken += key;
        lcd.setCursor(0,1); lcd.print(enteredToken);
      }
    }
  }

  if (powerActive) {
    long remaining = expiryTime.unixtime() - rtc.now().unixtime();
    if (remaining <= 0) {
      digitalWrite(RELAY_PIN, HIGH); // OFF
      powerActive = false;
      lcd.clear(); lcd.print("Credit Ended"); delay(2000); lcd.clear();
      reportStatusToServer(false, currentToken, 0);
      currentToken = "";
    } else {
      lcd.setCursor(0,0); lcd.print("Power Active   ");
      int minutes = remaining / 60, seconds = remaining % 60;
      lcd.setCursor(0,1);
      lcd.printf("Time: %02d:%02d     ", minutes, seconds);
      if (millis() - lastStatusReport > STATUS_REPORT_INTERVAL) {
        reportStatusToServer(true, currentToken, remaining);
        lastStatusReport = millis();
      }
    }
  }

  if (WiFi.status() != WL_CONNECTED) {
    wifiConnected = false;
    if (!powerActive) connectToWiFi();
  }
}
