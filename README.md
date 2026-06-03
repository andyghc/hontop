# ◈ Hontop — Honcho Dashboard

A lightweight, read-only dashboard for your self-hosted [Honcho](https://honcho.dev) memory server. Queries the Honcho API server-side and renders a clean, dark-themed HTML page with all your peers, sessions, messages, conclusions, and observations at a glance.

Built to scratch the itch when you're running Honcho locally and miss the hosted web portal.

## Features

- **Overview stats** — peers, sessions, messages, tokens, conclusions, observations
- **Peer list** — who's been talking, how many observations Honcho has on each
- **Session browser** — message counts, token usage with visual bars, users involved, latest message previews
- **Conclusions** — Honcho's reasoned insights about each peer
- **Observations** — the raw timestamped observations Honcho has logged per peer
- **Refreshes on page load** — always shows the latest data from your Honcho API

## Quick Start

### Prerequisites

- Python 3.11+
- A running Honcho API server (self-hosted)
- `fastapi` and `uvicorn[standard]` installed (`pip install fastapi 'uvicorn[standard]'`)

### Run

```bash
# Clone
git clone https://github.com/andyghc/hontop.git
cd hontop

# Run (default port 8080)
python app.py

# Or with a different port
HONTOP_PORT=9090 python app.py
```

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `HONCHO_API_URL` | `http://localhost:8000` | Base URL of your Honcho API |
| `HONCHO_WORKSPACE` | `hermes` | Workspace to display |
| `HONTOP_PORT` | `8080` | Port for the dashboard server |

### Systemd Service

A systemd service file is included:

```bash
sudo tee /etc/systemd/system/hontop.service > /dev/null << 'SVC'
[Unit]
Description=Hontop — Honcho Dashboard
After=network.target

[Service]
Type=simple
User=andy
WorkingDirectory=/opt/hontop
Environment=HONCHO_API_URL=http://localhost:8000
Environment=HONCHO_WORKSPACE=hermes
Environment=HONTOP_PORT=8080
ExecStart=/usr/local/bin/python /opt/hontop/app.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
SVC

sudo systemctl daemon-reload
sudo systemctl enable --now hontop
```

## How It Works

Hontop is a single-file FastAPI application. When you load the dashboard in your browser:

1. The server queries the Honcho v3 API for all peers, sessions, messages, conclusions, and contexts
2. It renders a complete HTML page server-side using string templating
3. No JavaScript frameworks, no build step, no database — just the Python stdlib + FastAPI

All API calls go server-to-server (no CORS issues), because Honcho on localhost typically doesn't have CORS headers for cross-origin browser access.

## API Endpoints Used

| Honcho Endpoint | What it gets |
|---|---|
| `POST /v3/workspaces/{id}/peers/list` | All peers |
| `GET /v3/workspaces/{id}/peers/{pid}/context` | Observations per peer |
| `GET /v3/workspaces/{id}/peers/{pid}/card` | Peer card |
| `POST /v3/workspaces/{id}/sessions/list` | All sessions |
| `POST /v3/workspaces/{id}/sessions/{sid}/messages/list` | Messages per session |
| `POST /v3/workspaces/{id}/conclusions/list` | All conclusions |

## License

Apache 2.0 — see [LICENSE](LICENSE).
