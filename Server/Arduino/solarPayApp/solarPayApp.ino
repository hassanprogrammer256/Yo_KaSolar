#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <Keypad.h>
#include <RTClib.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

// WiFi credentials
const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";

// Server details
const char* serverUrl = "http://192.168.1.XXX:8000"; // Replace with your Django server IP
const char* verifyTokenEndpoint = "/api/verify-token/";
const char* reportStatusEndpoint = "/api/report-status/";

LiquidCrystal_I2C lcd(0x27, 16, 2);
RTC_DS3231 rtc;

// Relay Pin
#define RELAY_PIN 18

// Keypad Setup
const byte ROWS = 4;
const byte COLS = 4;

char keys[ROWS][COLS] = {
  {'1','2','3','A'},
  {'4','5','6','B'},
  {'7','8','9','C'},
  {'*','0','#','D'}
};

byte rowPins[ROWS] = {13, 12, 14, 27};
byte colPins[COLS] = {26, 25, 33, 32};

Keypad keypad = Keypad(makeKeymap(keys), rowPins, colPins, ROWS, COLS);

String enteredToken = "";
String currentToken = "";
DateTime expiryTime;
bool powerActive = false;
bool wifiConnected = false;
unsigned long lastStatusReport = 0;
const unsigned long STATUS_REPORT_INTERVAL = 30000; // Report status every 30 seconds

void setup() {
  Serial.begin(115200);

  pinMode(RELAY_PIN, OUTPUT);
  digitalWrite(RELAY_PIN, HIGH); // Active-LOW relay OFF at startup

  lcd.init();
  lcd.backlight();

  // Initialize RTC
  if (!rtc.begin()) {
    lcd.clear();
    lcd.print("RTC Error");
    while (1);
  }

  if (rtc.lostPower()) {
    rtc.adjust(DateTime(F(__DATE__), F(__TIME__)));
  }

  // Connect to WiFi
  connectToWiFi();

  lcd.clear();
  lcd.print("PAYG SYSTEM");
  delay(2000);
  lcd.clear();
  lcd.print("Ready");
  delay(1000);
  lcd.clear();
}

void connectToWiFi() {
  lcd.clear();
  lcd.print("Connecting WiFi");
  WiFi.begin(ssid, password);
  
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(1000);
    lcd.setCursor(0, 1);
    lcd.print(".");
    attempts++;
  }
  
  if (WiFi.status() == WL_CONNECTED) {
    wifiConnected = true;
    lcd.clear();
    lcd.print("WiFi Connected");
    delay(1000);
    Serial.println("Connected to WiFi");
    Serial.print("IP: ");
    Serial.println(WiFi.localIP());
  } else {
    wifiConnected = false;
    lcd.clear();
    lcd.print("WiFi Failed");
    delay(2000);
  }
}

bool verifyTokenWithServer(String token) {
  if (!wifiConnected) {
    connectToWiFi();
    if (!wifiConnected) {
      return false;
    }
  }

  HTTPClient http;
  String url = String(serverUrl) + String(verifyTokenEndpoint);
  http.begin(url);
  http.addHeader("Content-Type", "application/json");
  
  // Create JSON payload
  StaticJsonDocument<200> doc;
  doc["token"] = token;
  doc["solar_id"] = "YOUR_SOLAR_ID"; // Replace with your solar unit identifier
  
  String jsonString;
  serializeJson(doc, jsonString);
  
  int httpResponseCode = http.POST(jsonString);
  
  if (httpResponseCode > 0) {
    String response = http.getString();
    Serial.println("Response: " + response);
    
    StaticJsonDocument<200> responseDoc;
    DeserializationError error = deserializeJson(responseDoc, response);
    
    if (!error) {
      bool success = responseDoc["success"] | false;
      if (success) {
        int duration = responseDoc["duration"] | 300; // Default 5 minutes in seconds
        currentToken = token;
        return true;
      }
    }
  } else {
    Serial.println("Error sending HTTP request");
    wifiConnected = false; // Force reconnection attempt next time
  }
  
  http.end();
  return false;
}

void reportStatusToServer(bool isActive, String token, int secondsRemaining) {
  if (!wifiConnected) {
    return;
  }

  HTTPClient http;
  String url = String(serverUrl) + String(reportStatusEndpoint);
  http.begin(url);
  http.addHeader("Content-Type", "application/json");
  
  StaticJsonDocument<256> doc;
  doc["solar_id"] = "YOUR_SOLAR_ID"; // Replace with your solar unit identifier
  doc["status"] = isActive ? "active" : "inactive";
  doc["token"] = token;
  doc["seconds_remaining"] = secondsRemaining;
  doc["timestamp"] = rtc.now().unixtime();
  
  String jsonString;
  serializeJson(doc, jsonString);
  
  int httpResponseCode = http.POST(jsonString);
  http.end();
}

void loop() {
  if (!powerActive) {
    lcd.setCursor(0, 0);
    lcd.print("Enter Token    ");

    char key = keypad.getKey();

    if (key) {
      Serial.print("Key Pressed: ");
      Serial.println(key);

      if (key == '#') {
        lcd.clear();
        lcd.print("Verifying...");
        
        if (verifyTokenWithServer(enteredToken)) {
          DateTime now = rtc.now();
          
          // Get duration from server response (default 5 minutes)
          int durationSeconds = 300; // This should come from server response
          
          expiryTime = now + TimeSpan(0, 0, durationSeconds / 60, durationSeconds % 60);
          
          digitalWrite(RELAY_PIN, LOW); // Relay ON (active LOW)
          powerActive = true;
          
          lcd.clear();
          lcd.print("Token Valid");
          delay(1000);
          lcd.clear();
          
          // Report initial status
          reportStatusToServer(true, enteredToken, durationSeconds);
        } else {
          lcd.clear();
          lcd.print("Invalid Token");
          delay(1500);
          lcd.clear();
        }

        enteredToken = "";
      } else if (key == '*') {
        enteredToken = "";
        lcd.setCursor(0, 1);
        lcd.print("                ");
      } else {
        enteredToken += key;
        lcd.setCursor(0, 1);
        lcd.print(enteredToken);
      }
    }
  }

  if (powerActive) {
    DateTime now = rtc.now();
    long remaining = expiryTime.unixtime() - now.unixtime();

    if (remaining <= 0) {
      // Power expired
      digitalWrite(RELAY_PIN, HIGH);
      powerActive = false;
      
      lcd.clear();
      lcd.print("Credit Ended");
      delay(2000);
      lcd.clear();
      
      // Report status
      reportStatusToServer(false, currentToken, 0);
      currentToken = "";
    } else {
      // Display remaining time
      lcd.setCursor(0, 0);
      lcd.print("Power Active   ");

      int minutes = remaining / 60;
      int seconds = remaining % 60;
      
      lcd.setCursor(0, 1);
      lcd.print("Time: ");
      if (minutes < 10) lcd.print("0");
      lcd.print(minutes);
      lcd.print(":");
      if (seconds < 10) lcd.print("0");
      lcd.print(seconds);
      lcd.print("     ");
      
      // Report status periodically
      if (millis() - lastStatusReport > STATUS_REPORT_INTERVAL) {
        reportStatusToServer(true, currentToken, remaining);
        lastStatusReport = millis();
      }
    }
  }
  
  // Check WiFi connection periodically
  if (WiFi.status() != WL_CONNECTED) {
    wifiConnected = false;
    if (!powerActive) {
      // Try to reconnect if not active (avoid interrupting power)
      connectToWiFi();
    }
  }
}
