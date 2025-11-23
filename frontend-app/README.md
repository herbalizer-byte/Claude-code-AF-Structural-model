# WENDI Approval Dashboard

Real-time approval dashboard for WENDI HumanTask safety gates (Phase 7.4).

## Features

- **Real-time Updates**: WebSocket-powered live updates for new tasks and status changes
- **7 Task Categories**: Financial, Credentials, IP, Research Data, External Comms, Calendar, Critical Documents
- **Risk-based Color Coding**: Green (low), Yellow (medium), Red (high)
- **Keyboard Navigation**: Arrow keys or J/K to navigate, A to approve, D to deny, S to defer
- **Mobile Responsive**: Works on desktop, tablet, and mobile devices
- **Neurodiversity-First Design**: Clear hierarchy, minimal text, obvious actions

## Getting Started

### Prerequisites

- Node.js 18+ and npm
- Backend API running with HumanTask endpoints

### Installation

```bash
cd frontend-app
npm install
```

### Configuration

Create a `.env` file based on `.env.example`:

```bash
cp .env.example .env
```

Edit `.env` to point to your backend:

```
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000
```

### Development

```bash
npm run dev
```

Open http://localhost:3000/dashboard in your browser.

### Build

```bash
npm run build
```

The build output will be in the `dist/` directory.

### Preview Production Build

```bash
npm run preview
```

## Backend API Endpoints

The dashboard expects the following backend endpoints:

### REST API

- `GET /api/humantask/pending` - Get all pending tasks
  - Response: `{ tasks: HumanTask[] }` or `HumanTask[]`

- `POST /api/humantask/{id}/approve` - Approve a task
  - Body: `{ reason?: string }`
  - Response: `HumanTask`

- `POST /api/humantask/{id}/deny` - Deny a task
  - Body: `{ reason?: string }`
  - Response: `HumanTask`

- `POST /api/humantask/{id}/defer` - Defer a task
  - Body: `{ deferUntil?: string, reason?: string }`
  - Response: `HumanTask`

### WebSocket

- `ws://[host]/ws/humantask/updates` - Real-time task updates

Expected message format:
```json
{
  "type": "task_created" | "task_updated" | "task_deleted",
  "task": { ... },
  "timestamp": "2025-11-23T00:00:00Z"
}
```

## HumanTask Data Model

```typescript
interface HumanTask {
  id: string;
  category: 'financial' | 'credentials' | 'IP' | 'research_data' | 'external_comms' | 'calendar' | 'critical_documents';
  description: string;
  riskLevel: 'low' | 'medium' | 'high';
  createdAt: string; // ISO 8601
  status: 'pending' | 'approved' | 'denied' | 'deferred';
  auditHash?: string;
  metadata?: Record<string, any>;
}
```

## Project Structure

```
frontend-app/
├── src/
│   ├── components/
│   │   ├── ApprovalDashboard.tsx  # Main dashboard component
│   │   └── TaskCard.tsx           # Individual task card
│   ├── hooks/
│   │   └── useApprovalWebSocket.ts # WebSocket hook
│   ├── services/
│   │   └── approvalService.ts     # API service
│   ├── types/
│   │   └── humanTask.ts           # TypeScript types
│   ├── utils/
│   │   └── formatters.ts          # Utility functions
│   ├── config/
│   │   └── api.ts                 # API configuration
│   ├── App.tsx                    # Root component
│   ├── main.tsx                   # Entry point
│   └── index.css                  # Global styles
├── package.json
├── tsconfig.json
├── vite.config.ts
└── tailwind.config.js
```

## Keyboard Shortcuts

- **↑ / K**: Move up
- **↓ / J**: Move down
- **A**: Approve selected task
- **D**: Deny selected task
- **S**: Defer selected task

## Design Principles

- **Neurodiversity First**: Clear visual hierarchy, minimal cognitive load
- **ADHD Friendly**: Obvious primary actions, no clutter
- **Accessibility**: Keyboard navigation, clear color coding
- **Mobile Ready**: Responsive design for all screen sizes
