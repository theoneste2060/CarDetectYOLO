/*
 * NodeMCU (ESP8266) Traffic Light Controller
 * Fetches traffic_states from Flask API and controls 4 LEDs (Green, Yellow, Red for each direction)
 * Author: Your Name
 * Date: 2025-07-27
 */

#include <ESP8266WiFi.h>
#include <ESP8266HTTPClient.h>
#include <ArduinoJson.h>

// WiFi credentials
const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";

// API endpoint (change IP to your server's IP)
const char* api_url = "http://192.168.1.100:5001/nodemcu_states";

// LED pin assignments (change as needed)
const int ledPins[4][3] = {
  {D1, D2, D3}, // Camera 0: Green, Yellow, Red
  {D4, D5, D6}, // Camera 1: Green, Yellow, Red
  {D7, D8, D0}, // Camera 2: Green, Yellow, Red
  {D9, D10, D11} // Camera 3: Green, Yellow, Red (adjust for your board)
};

void setup() {
  Serial.begin(115200);
  // Set all LED pins as OUTPUT
  for (int i = 0; i < 4; i++) {
    for (int j = 0; j < 3; j++) {
      pinMode(ledPins[i][j], OUTPUT);
      digitalWrite(ledPins[i][j], LOW);
    }
  }
  WiFi.begin(ssid, password);
  Serial.print("Connecting to WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nWiFi connected!");
}

void loop() {
  if (WiFi.status() == WL_CONNECTED) {
    HTTPClient http;
    http.begin(api_url);
    int httpCode = http.GET();
    if (httpCode == 200) {
      String payload = http.getString();
      StaticJsonDocument<256> doc;
      DeserializationError error = deserializeJson(doc, payload);
      if (!error) {
        JsonArray states = doc["traffic_states"].as<JsonArray>();
        for (int i = 0; i < 4; i++) {
          int state = states[i];
          // 0 = Green, 1 = Yellow, 2 = Red
          digitalWrite(ledPins[i][0], state == 0 ? HIGH : LOW); // Green
          digitalWrite(ledPins[i][1], state == 1 ? HIGH : LOW); // Yellow
          digitalWrite(ledPins[i][2], state == 2 ? HIGH : LOW); // Red
        }
      } else {
        Serial.println("JSON parse error");
      }
    } else {
      Serial.print("HTTP error: ");
      Serial.println(httpCode);
    }
    http.end();
  } else {
    Serial.println("WiFi not connected!");
  }
  delay(500); // Poll every 0.5 seconds
}
