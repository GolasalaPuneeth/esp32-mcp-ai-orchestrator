I’ll map the firmware setup and flashing details first, then provide an accurate README draft.

Read 
Completed with input: {
  "path": "/home/ubuntu/esp32-mcp-ai-orchestrator/esp_firmware/README.md"
}

Read 
Completed with input: {
  "path": "/home/ubuntu/esp32-mcp-ai-orchestrator/esp_firmware/ESP_Firmware.cpp"
}

Read 
Completed with input: {
  "path": "/home/ubuntu/esp32-mcp-ai-orchestrator/README.md"
}

Read 
Completed with input: {
  "path": "/home/ubuntu/esp32-mcp-ai-orchestrator/compose.yaml"
}

Read 
Completed with input: {
  "path": "/home/ubuntu/esp32-mcp-ai-orchestrator/mosquitto_mqtt/config/mosquitto.conf"
}

Search for `esp/light|esp/ack|esp32`

Search for `platformio|Arduino|ESP32`

I’m in read-only mode, so I can’t apply the change directly. Replace `esp_firmware/README.md` with:

```markdown
# ⚡ ESP32 Firmware Installation & Flashing Guide

A simple step-by-step guide for installing, configuring, uploading, and testing the ESP32 MQTT firmware.

**SEO keywords:** ESP32 firmware, ESP32 Arduino IDE setup, ESP32 PlatformIO, ESP32 MQTT, ESP32 flashing, ESP32 LED control, Wi-Fi MQTT tutorial.

## 🧰 1. Requirements

### Hardware
- ✅ ESP32 development board
- ✅ USB data cable
- ✅ LED connected to GPIO 2, or use the onboard LED

### Software
- ✅ [Arduino IDE](https://www.arduino.cc/en/software) or [PlatformIO](https://platformio.org/)
- ✅ Wi-Fi network
- ✅ Docker MQTT broker running on the host computer

## 🧩 2. Install the ESP32 Board

### Arduino IDE

1. Open **Arduino IDE**.
2. Go to **File → Preferences**.
3. Add this URL to **Additional Boards Manager URLs**:

```text
https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
```

4. Open **Tools → Board → Boards Manager**.
5. Search for `esp32`.
6. Install **ESP32 by Espressif Systems**.
7. Select **ESP32 Dev Module** under **Tools → Board → ESP32 Arduino**.

## 📦 3. Install Arduino Libraries

Open **Sketch → Include Library → Manage Libraries**.

Install:

- `PubSubClient`
- `ArduinoJson`

`WiFi.h` is included with the ESP32 board package.

## 🌐 4. Start the MQTT Broker

From the project root:

```bash
docker compose up -d mqtt
```

Check that the broker is running:

```bash
docker ps
```

The MQTT broker listens on port `1883`.

```mermaid
flowchart LR
    A[💻 Host Computer] -->|MQTT Port 1883| B[📡 Mosquitto Broker]
    C[📟 ESP32] <-->|Wi-Fi MQTT| B
```

## ⚙️ 5. Configure the Firmware

Open `ESP_Firmware.cpp`.

Replace:

```cpp
const char* WIFI_SSID     = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
```

With your Wi-Fi credentials:

```cpp
const char* WIFI_SSID     = "MyHomeWiFi";
const char* WIFI_PASSWORD = "MyPassword";
```

Set the MQTT server to the host computer's local IP address:

```cpp
const char* MQTT_SERVER = "192.168.1.50";
const int MQTT_PORT = 1883;
```

> 🖥️ Find the host IP with `ipconfig` on Windows or `ip a` on Linux.

Do not use `localhost`, `127.0.0.1`, or `broker.hivemq.com` unless the ESP32 can reach that address.

## 💾 6. Open and Upload the Firmware

### Arduino IDE Method

1. Copy the contents of `ESP_Firmware.cpp`.
2. Create a new sketch.
3. Replace the generated code with the firmware contents.
4. Save the sketch.
5. Connect the ESP32 using USB.
6. Select the correct USB port:
   - **Tools → Port**
7. Select:
   - **Board:** ESP32 Dev Module
   - **Upload Speed:** 115200
8. Click **Upload** ⬆️.

### PlatformIO Method

Create a PlatformIO ESP32 project:

```bash
pio project init --board esp32dev
```

Copy `ESP_Firmware.cpp` into the project `src/` folder.

Build and upload:

```bash
pio run --target upload
```

## 🔌 7. Open the Serial Monitor

Open **Tools → Serial Monitor** in Arduino IDE.

Set the baud rate to:

```text
115200
```

Expected startup output:

```text
[WIFI] connected, IP=192.168.x.x
[MQTT] subscribed to esp/light
```

## 🧪 8. Test MQTT Commands

### Turn the LED ON

```bash
docker exec mosquitto_mqtt mosquitto_pub \
  -h localhost \
  -t esp/light \
  -m '{"LIGHT":"ON"}'
```

### Turn the LED OFF

```bash
docker exec mosquitto_mqtt mosquitto_pub \
  -h localhost \
  -t esp/light \
  -m '{"LIGHT":"OFF"}'
```

### Blink the LED

```bash
docker exec mosquitto_mqtt mosquitto_pub \
  -h localhost \
  -t esp/light \
  -m '{"BLINK":3}'
```

### Check LED Status

```bash
docker exec mosquitto_mqtt mosquitto_pub \
  -h localhost \
  -t esp/light \
  -m '{"LIGHT":"STATUS"}'
```

## 👀 9. Monitor Device Responses

Subscribe to acknowledgements:

```bash
docker exec mosquitto_mqtt mosquitto_sub \
  -h localhost \
  -t esp/ack \
  -v
```

Example response:

```json
{"CURRENT_DEVICE_STATUS":"ON"}
```

## 🗺️ Command Flow

```mermaid
sequenceDiagram
    participant User
    participant MQTT as MQTT Broker
    participant ESP as ESP32
    participant LED as GPIO 2 LED

    User->>MQTT: Publish JSON command
    MQTT->>ESP: Deliver esp/light message
    ESP->>LED: Turn ON, OFF, or BLINK
    ESP->>MQTT: Publish esp/ack status
    MQTT->>User: Return acknowledgement
```

## ❗ Troubleshooting

### ESP32 will not upload

- Check that the USB cable supports data.
- Select the correct USB port.
- Hold **BOOT** while uploading if prompted.
- Confirm **ESP32 Dev Module** is selected.
- Try a different USB cable or port.

### Wi-Fi connection fails

- Confirm the Wi-Fi SSID and password.
- Make sure the ESP32 supports the selected Wi-Fi band.
- Check that the router allows IoT devices to connect.
- Open the Serial Monitor at `115200` baud.

### MQTT connection fails

- The ESP32 and host must be on the same network.
- Set `MQTT_SERVER` to the host computer's LAN IP.
- Verify port `1883` is not blocked.
- Confirm Mosquitto is running:

```bash
docker compose ps mqtt
```

### LED does not change

- Confirm the LED uses GPIO 2.
- Verify the MQTT command JSON format.
- Open the Serial Monitor and check for `[MQTT]` or `[JSON]` messages.
- Try subscribing to `esp/ack` for status responses.

## ✅ MQTT Reference

| Command | Example payload |
|---|---|
| Turn on | `{"LIGHT":"ON"}` |
| Turn off | `{"LIGHT":"OFF"}` |
| Check status | `{"LIGHT":"STATUS"}` |
| Blink | `{"BLINK":3}` |

**Topics**

| Purpose | Topic |
|---|---|
| ESP32 commands | `esp/light` |
| ESP32 acknowledgements | `esp/ack` |
```

