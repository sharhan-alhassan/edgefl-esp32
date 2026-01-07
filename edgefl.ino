#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

// ============ CONFIGURATION ============
const char* WIFI_SSID = "LTE-WiFi_D978";            // Wifi SSid 
const char* WIFI_PASSWORD = "db65d978";             // Wifi Password 
const char* SERVER_IP = "192.168.188.50";           // Server IP 
const int SERVER_PORT = 6000;                       // Server Port 

// Training parameters
const int TRAINING_DELAY_MS = 15000;  // Wait 15 seconds between rounds

// ============ GLOBAL VARIABLES ============
float global_weights[785];
float global_bias = 0.0;

// Simulated local training data (10 samples)
// In real implementation, this would be actual MNIST data
float local_data[10][784];  // 10 samples, 784 pixels each
int local_labels[10];        // Binary labels (0 or 1)

// ============ SETUP ============
void setup() {
  Serial.begin(115200);
  delay(1000);
  
  Serial.println("\n\n========================================");
  Serial.println("EdgeFL ESP32 Client Starting...");
  Serial.println("========================================\n");
  
  // Connect to WiFi
  connectWiFi();
  
  // Initialize simulated training data
  initializeLocalData();
  
  Serial.println("Setup complete! Starting FL rounds...\n");
}

// ============ MAIN LOOP ============
void loop() {
  // Check WiFi connection
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi disconnected! Reconnecting...");
    connectWiFi();
    return;
  }
  
  Serial.println("\n========== NEW FL ROUND ==========");
  
  // Step 1: Download global model
  if (!downloadModel()) {
    Serial.println("Failed to download model. Retrying in 5s...");
    delay(5000);
    return;
  }
  
  // Step 2: Train locally
  unsigned long train_start = millis();
  float* gradient_weights = new float[785];
  float gradient_bias = 0.0;
  
  computeGradient(gradient_weights, &gradient_bias);
  
  unsigned long training_time = millis() - train_start;
  
  Serial.printf("Local training completed in %lu ms\n", training_time);
  
  // Step 3: Upload gradient
  if (!uploadGradient(gradient_weights, gradient_bias, training_time)) {
    Serial.println("Failed to upload gradient. Retrying in 5s...");
    delete[] gradient_weights;
    delay(5000);
    return;
  }
  
  delete[] gradient_weights;
  
  Serial.println("Round completed successfully!");
  Serial.printf("Waiting %d seconds before next round...\n", TRAINING_DELAY_MS / 1000);
  
  delay(TRAINING_DELAY_MS);
}

// ============ WIFI CONNECTION ============
void connectWiFi() {
  Serial.printf("Connecting to WiFi: %s\n", WIFI_SSID);
  
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(500);
    Serial.print(".");
    attempts++;
  }
  
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\n✓ WiFi Connected!");
    Serial.print("ESP32 IP: ");
    Serial.println(WiFi.localIP());
    Serial.print("Signal Strength: ");
    Serial.print(WiFi.RSSI());
    Serial.println(" dBm");
  } else {
    Serial.println("\n✗ WiFi Connection Failed!");
    Serial.println("Check SSID and password, then reset ESP32");
    while(1) { delay(1000); }  // Halt
  }
}

// ============ DOWNLOAD MODEL ============
bool downloadModel() {
  Serial.println("\n[1/3] Downloading global model...");
  
  HTTPClient http;
  String url = String("http://") + SERVER_IP + ":" + SERVER_PORT + "/get_model";
  
  http.begin(url);
  http.setTimeout(10000);  // 10 second timeout
  
  int httpCode = http.GET();
  
  if (httpCode == HTTP_CODE_OK) {
    String payload = http.getString();
    
    // Parse JSON
    DynamicJsonDocument doc(100000);  // Large buffer for 785 floats
    DeserializationError error = deserializeJson(doc, payload);
    
    if (error) {
      Serial.printf("JSON parsing failed: %s\n", error.c_str());
      http.end();
      return false;
    }
    
    // Extract weights
    JsonArray weights = doc["weights"];
    for (int i = 0; i < 785; i++) {
      global_weights[i] = weights[i];
    }
    global_bias = doc["bias"];
    
    int round = doc["round"];
    
    Serial.printf("✓ Model downloaded (Round %d)\n", round);
    http.end();
    return true;
    
  } else {
    Serial.printf("✗ HTTP GET failed: %d\n", httpCode);
    http.end();
    return false;
  }
}

// ============ COMPUTE GRADIENT (SIMULATED TRAINING) ============
void computeGradient(float* gradient_weights, float* gradient_bias) {
  Serial.println("\n[2/3] Computing gradient (local training)...");
  
  // Initialize gradient to zero
  for (int i = 0; i < 785; i++) {
    gradient_weights[i] = 0.0;
  }
  *gradient_bias = 0.0;
  
  // Simulate gradient computation
  // In real implementation, this would be actual backpropagation
  for (int sample = 0; sample < 10; sample++) {
    // Forward pass (simplified)
    float prediction = global_bias;
    for (int i = 0; i < 784; i++) {
      prediction += global_weights[i] * local_data[sample][i];
    }
    
    // Sigmoid activation
    prediction = 1.0 / (1.0 + exp(-prediction));
    
    // Error
    float error = prediction - local_labels[sample];
    
    // Gradient accumulation
    *gradient_bias += error;
    for (int i = 0; i < 784; i++) {
      gradient_weights[i] += error * local_data[sample][i];
    }
  }
  
  // Average gradient
  *gradient_bias /= 10.0;
  for (int i = 0; i < 785; i++) {
    gradient_weights[i] /= 10.0;
  }
  
  Serial.println("✓ Gradient computed");
}

// ============ UPLOAD GRADIENT ============
bool uploadGradient(float* gradient_weights, float gradient_bias, unsigned long training_time) {
  Serial.println("\n[3/3] Uploading gradient...");
  
  HTTPClient http;
  String url = String("http://") + SERVER_IP + ":" + SERVER_PORT + "/upload_gradient";
  
  // Build JSON payload
  DynamicJsonDocument doc(100000);
  JsonArray weights = doc.createNestedArray("gradient_weights");
  
  for (int i = 0; i < 785; i++) {
    weights.add(gradient_weights[i]);
  }
  
  doc["gradient_bias"] = gradient_bias;
  doc["training_time_ms"] = training_time;
  
  String jsonString;
  serializeJson(doc, jsonString);
  
  // Send POST request
  http.begin(url);
  http.addHeader("Content-Type", "application/json");
  http.setTimeout(10000);
  
  int httpCode = http.POST(jsonString);
  
  if (httpCode == HTTP_CODE_OK) {
    String response = http.getString();
    Serial.println("✓ Gradient uploaded successfully");
    Serial.println(response);
    http.end();
    return true;
  } else {
    Serial.printf("✗ HTTP POST failed: %d\n", httpCode);
    http.end();
    return false;
  }
}

// ============ INITIALIZE LOCAL DATA (SIMULATED) ============
void initializeLocalData() {
  Serial.println("Initializing simulated local training data...");
  
  // Generate random "MNIST-like" data
  randomSeed(analogRead(0));
  
  for (int i = 0; i < 10; i++) {
    // Random pixels (normalized 0-1)
    for (int j = 0; j < 784; j++) {
      local_data[i][j] = random(0, 100) / 100.0;
    }
    
    // Random binary label
    local_labels[i] = random(0, 2);
  }
  
  Serial.println("✓ Local data initialized (10 samples)");
}