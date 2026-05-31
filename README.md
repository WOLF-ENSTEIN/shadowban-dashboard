# Shiori Tamano Shadowban Dashboard

Security operations dashboard for tracking and flagging 23 local competitors who may attempt corporate espionage or sabotage via the booking system.

## Architecture

- **Backend**: Python FastAPI + PostgreSQL + WebSocket
- **Frontend**: React + TailwindCSS (dark mode)
- **Database**: PostgreSQL (Railway)
- **Email**: SMTP via info@shioritamano.com
- **Hosting**: Railway

## Setup

### Backend
```bash
cd backend
pip install -r requirements.txt
python seed.py  # Seeds 23 competitors from Excel data
uvicorn main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Deploy to Railway
```bash
railway init
railway add --database postgres
railway up
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/competitors` | List all 23 competitors |
| GET | `/api/shadowbans` | List all active bans |
| POST | `/api/shadowbans` | Create new ban |
| GET | `/api/shadowbans/{id}` | Get single ban |
| DELETE | `/api/shadowbans/{id}` | Remove ban |
| GET | `/api/events` | List all events |
| GET | `/api/stats` | Dashboard statistics |
| POST | `/api/shadowbans/{id}/attempt` | Record access attempt |
| POST | `/api/webhook/ota-intercept` | OTA webhook endpoint |
| GET | `/api/notifications` | Email notification log |
| WS | `/ws` | WebSocket for live updates |

## Dashboard Panels

1. **Flag Counter** — Real-time badges: total bans, attempts today, emails sent
2. **Competitor Map** — Visual grid showing all 23 competitors with threat status (GREEN/AMBER/RED/BLACK)
3. **Add Ban Form** — Manual entry with competitor dropdown, IP, reason, tier
4. **Shadowban Registry** — Table of all banned entities with tier, attempts, dates
5. **Activity Feed** — Timeline of events (ban created → access attempted → OTA intercept)
6. **Notification Log** — History of all emails sent with status

## Ban Tiers

- **GREEN** — Trusted, no restrictions
- **AMBER** — Monitored, heightened security deposit
- **RED** — Blocked, manual vetting required
- **BLACK** — Shadow banned, phantom inventory protocol active
