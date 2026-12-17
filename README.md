# NetLens — Network Protocol & Packet Visualizer

A full-stack Computer Networks observatory that traces the complete lifecycle of an HTTPS request in real time—from typing a URL to loading a webpage.

## What It Traces
1. **URL Parsing** — Breaks down scheme, hostname, port, and path.
2. **DNS Resolution (UDP/53)** — Resolves IPv4 `A` records and reports TTL.
3. **TCP 3-Way Handshake** — Measures `SYN -> SYN-ACK -> ACK` connection timing and captures ephemeral/server ports.
4. **TLS Security Handshake** — Inspects TLS version, cipher suite, and Certificate Authority issuer.
5. **HTTP Request & Response** — Displays HTTP version, status code, content type, and payload size.

## Tech Stack
* **Backend:** Python, FastAPI, Uvicorn, `dnspython`, `socket`, `ssl`, `httpx`
* **Frontend:** React, Vite, Tailwind CSS, Lucide Icons

## Run Locally

### 1. Backend
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install fastapi uvicorn dnspython httpx
uvicorn main:app --reload
