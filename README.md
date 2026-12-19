# Omni-Channel MCP Gateway

This project demonstrates an end-to-end **Model Context Protocol (MCP)** workflow across ESP32 hardware, MQTT, PostgreSQL, and SMTP.

An MCP-capable AI client can use the FastMCP gateway to:

- Turn an ESP32 LED on or off.
- Blink the LED a specified number of times.
- Query the LED status.
- Retrieve and filter database metrics.
- Retrieve logs for a named user.
- Send HTML email through a local SMTP server.

The Docker Compose stack starts the MCP server and inspector, MQTT broker, PostgreSQL database, pgAdmin, and Mailpit.

## Architecture

```mermaid

flowchart TB
    %% Client Layer
    subgraph CLIENT["🧑‍💻 CLIENT LAYER"]
        direction LR
        USER["AI Client"]
        INSPECTOR["MCP Inspector<br/>:6274"]
    end

    %% Application Layer
    subgraph APP["⚙️ APPLICATION LAYER"]
        MCP["FastMCP Server<br/>:8003<br/><b>Tools & Resources</b>"]
    end

    %% Infrastructure Layer
    subgraph INFRA["🐳 DOCKER COMPOSE INFRASTRUCTURE"]
        direction LR

        MQTT[("Mosquitto MQTT<br/>:1883")]
        DB[("PostgreSQL<br/>:5432")]
        PG["pgAdmin<br/>:5050"]
        MAIL["Mailpit<br/>SMTP :1025<br/>Inbox :8025"]
    end

    %% Hardware Layer
    subgraph HARDWARE["🔌 HARDWARE LAYER"]
        ESP["ESP32<br/>LED · GPIO 2"]
    end

    %% Client Connections
    USER --> MCP
    INSPECTOR <-->|"MCP Protocol"| MCP

    %% Application Connections
    MCP <-->|"Publish / Subscribe"| MQTT
    MCP <-->|"SQL Queries"| DB
    MCP -->|"Send Email"| MAIL

    %% Hardware Communication
    MQTT <-->|"esp/light · esp/ack"| ESP

    %% Database Administration
    PG <-->|"Database Management"| DB

    %% Styling
    classDef client fill:#1e3a5f,stroke:#60a5fa,color:#ffffff,stroke-width:2px
    classDef app fill:#164e63,stroke:#22d3ee,color:#ffffff,stroke-width:3px
    classDef infra fill:#3b2f63,stroke:#a78bfa,color:#ffffff,stroke-width:2px
    classDef hardware fill:#14532d,stroke:#4ade80,color:#ffffff,stroke-width:2px

    class USER,INSPECTOR client
    class MCP app
    class MQTT,DB,PG,MAIL infra
    class ESP hardware

    style CLIENT fill:#0f172a,stroke:#64748b,stroke-width:1px,color:#ffffff
    style APP fill:#082f49,stroke:#22d3ee,stroke-width:1px,color:#ffffff
    style INFRA fill:#1e1b4b,stroke:#a78bfa,stroke-width:1px,color:#ffffff
    style HARDWARE fill:#052e16,stroke:#4ade80,stroke-width:1px,color:#ffffff

```

## MCP Capabilities

### Tools

| Name | Parameters | Description |
|---|---|---|
| `light_control` | `switch: boolean` | Publishes `{"LIGHT":"ON"}` or `{"LIGHT":"OFF"}` to the MQTT command topic. |
| `light_blink` | `no_time: integer` | Publishes `{"BLINK":no_time}` to the MQTT command topic. |
| `send_html_email` | `recipient`, `subject`, `html_content` | Sends an HTML email through the configured SMTP server. |

### Resources

| URI | Parameters | Description |
|---|---|---|
| `light://status` | None | Requests the current tracked light state from the ESP32. |
| `light://metrics/{from_time}/{to_time}` | `DD-MM-YYYY HH:MM:SS` values | Queries database logs within an inclusive time range. |
| `light://user_list/{user_name}` | User name | Queries database logs for a named user. |

The resources are also exposed as tools by the `ResourcesAsTools` transform.

## Prerequisites

- Docker Engine with Docker Compose
- ESP32 development board
- USB data cable
- Arduino IDE or PlatformIO
- A Wi-Fi network that the ESP32 can reach
- A LAN route between the ESP32 and the Docker host

## Start the Docker Infrastructure

From the repository root:

```bash
docker compose up --build -d
docker compose ps
```

The compose services expose:

| Service | Address |
|---|---|
| FastMCP | `http://localhost:8003/mcp` |
| MCP Inspector | `http://localhost:6274` |
| MQTT broker | `localhost:1883` |
| PostgreSQL | `localhost:5432` |
| pgAdmin | `http://localhost:5050` |
| Mailpit inbox | `http://localhost:8025` |
| Mailpit SMTP | `localhost:1025` |

PostgreSQL and pgAdmin use the credentials currently configured in `compose.yaml`. Change these credentials before exposing the stack outside a trusted local network.

## Required Environment Variables

The FastMCP container needs values for the database, MQTT topics, and SMTP sender. Add the following entries to `compose.yaml` under `fastmcp_app.environment`, or provide equivalent container environment variables:

```yaml
environment:
  DATABASE_URL: postgresql+asyncpg://postgres:Admin123@db:5432/mcp_base
  TOPIC_PUB: esp/light
  TOPIC_ACK: esp/ack
  SMTP_HOST: mailpit
  SMTP_PORT: "1025"
  SENDER_EMAIL: noreply@example.com
```

Optional Gmail relay values for Mailpit can be stored in a root `.env` file:

```dotenv
GMAIL_USERNAME=your-account@gmail.com
GMAIL_APP_PASSWORD=your-gmail-app-password
SENDER_EMAIL=noreply@example.com
```

Do not commit real credentials.

After changing `compose.yaml`, recreate the stack:

```bash
docker compose up --build -d --force-recreate
```

## Flash the ESP32

Open `esp_firmware/ESP_Firmware.cpp` in Arduino IDE or PlatformIO.

Set your Wi-Fi credentials:

```cpp
const char* WIFI_SSID     = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
```

Set `MQTT_SERVER` to the LAN IP address of the computer running Docker:

```cpp
const char* MQTT_SERVER = "192.168.1.50";
const int   MQTT_PORT   = 1883;
```

Do not use `localhost` or `127.0.0.1` inside the firmware. From the ESP32's network perspective, those addresses refer to the ESP32 itself.

The firmware uses:

| Purpose | Topic or value |
|---|---|
| Commands | `esp/light` |
| Device acknowledgement | `esp/ack` |
| LED pin | GPIO 2 |
| Serial baud rate | `115200` |

Detailed Arduino IDE and PlatformIO instructions are available in [`esp_firmware/README.md`](esp_firmware/README.md).

## Test with MCP Inspector

1. Open `http://localhost:6274`.
2. Choose **Streamable HTTP**.
3. Enter `http://localhost:8003/mcp` as the server URL.
4. Connect to the server.
5. Open the **Tools** tab to call `light_control`, `light_blink`, or `send_html_email`.
6. Open the **Resources** tab to inspect `light://status` and the resource templates.

The ESP32 must be powered on and connected to the MQTT broker for hardware commands to receive an acknowledgement.

## Connect an AI Client

### Claude Desktop

Claude Desktop can use `mcp-remote` to connect to the HTTP server:

```json
{
  "mcpServers": {
    "esp32-mcp-gateway": {
      "command": "npx",
      "args": [
        "-y",
        "mcp-remote",
        "http://localhost:8003/mcp"
      ]
    }
  }
}
```

Restart Claude Desktop after saving the configuration.

### VS Code

Add an HTTP server to `.vscode/mcp.json`:

```json
{
  "servers": {
    "esp32-mcp-gateway": {
      "type": "http",
      "url": "http://localhost:8003/mcp"
    }
  }
}
```

Reload the VS Code window and open Copilot Chat in Agent Mode.

## Example Prompts

- **Hardware control:** `Turn on the ESP32 LED, then report the current light status.`
- **Blink:** `Blink the ESP32 LED 3 times.`
- **Database:** `Show the metrics for light events from 19-12-2026 00:00:00 to 19-12-2026 23:59:59.`
- **Email:** `Send an HTML status report to admin@example.com with subject "ESP32 Status".`
- **Cross-domain:** `Turn on the ESP32 LED, query the latest metrics, and send an HTML status report to admin@example.com.`

Open `http://localhost:8025` to inspect email captured by Mailpit.

## MQTT Command Reference

Publish commands to `esp/light`:

| Action | Payload |
|---|---|
| Turn on | `{"LIGHT":"ON"}` |
| Turn off | `{"LIGHT":"OFF"}` |
| Query status | `{"LIGHT":"STATUS"}` |
| Blink three times | `{"BLINK":3}` |

Monitor acknowledgements:

```bash
docker exec mosquitto_mqtt mosquitto_sub -h localhost -t esp/ack -v
```

## pgAdmin

Open `http://localhost:5050` and sign in with:

- Email: `admin@example.com`
- Password: `admin123`

Register a PostgreSQL server with:

- Host: `db`
- Port: `5432`
- Database: `mcp_base`
- Username: `postgres`
- Password: `Admin123`

Use secure credentials before deployment outside a local trusted environment.

## Troubleshooting

### MCP server is unreachable

```bash
docker compose ps
docker compose logs fastmcp_app
curl -I http://localhost:8003/mcp
```

Confirm the MCP client uses port `8003`, not `8000`.

### The ESP32 is not reachable

- Confirm the ESP32 and Docker host are on the same LAN or have a working route.
- Set `MQTT_SERVER` to the Docker host's LAN address.
- Confirm Mosquitto is running with `docker compose ps mqtt`.
- Confirm port `1883` is reachable.
- Open the ESP32 Serial Monitor at `115200` baud.

### MQTT commands return `Device not reachable`

- Subscribe to the acknowledgement topic:

  ```bash
  docker exec mosquitto_mqtt mosquitto_sub -h localhost -t esp/ack -v
  ```

- Publish a test command:

  ```bash
  docker exec mosquitto_mqtt mosquitto_pub -h localhost -t esp/light -m '{"LIGHT":"ON"}'
  ```

- Verify the ESP32 firmware uses `esp/light` and `esp/ack`.

### Database connection fails

Verify `DATABASE_URL` is available inside `fastmcp_app` and points to the `db` Compose service:

```text
postgresql+asyncpg://postgres:Admin123@db:5432/mcp_base
```

Check the service logs:

```bash
docker compose logs db fastmcp_app
```

## Stop the Stack

```bash
docker compose down
```

To remove PostgreSQL and application volumes as well:

```bash
docker compose down -v
```

## License

This project is released under the [Unlicense](LICENSE).
