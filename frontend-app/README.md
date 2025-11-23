# Research Network Frontend

Minimal React frontend for the WENDI Research Network module.

## Overview

This is a single-page React application that provides a dashboard view of:
- Research projects
- Lab members
- Experiments
- Paper corpus statistics

## Setup

### Prerequisites

- Node.js 16+ and npm
- Backend API running on `http://localhost:8000` (or configure `REACT_APP_API_URL`)

### Installation

```bash
cd frontend-app
npm install
```

### Running the Development Server

To run this component, you'll need to set up a build tool like Vite or Create React App:

**Option 1: Using Vite (Recommended)**

```bash
npm install -D vite @vitejs/plugin-react
```

Create `vite.config.ts`:
```typescript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
})
```

Create `index.html`:
```html
<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Research Network Dashboard</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

Create `src/main.tsx`:
```typescript
import React from 'react'
import ReactDOM from 'react-dom/client'
import ResearchDashboard from './components/ResearchDashboard'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <ResearchDashboard />
  </React.StrictMode>,
)
```

Then run:
```bash
npm run dev
```

**Option 2: Using Create React App**

```bash
npx create-react-app . --template typescript
# Copy ResearchDashboard.tsx to src/components/
# Update src/App.tsx to import and render ResearchDashboard
npm start
```

## Component Structure

### ResearchDashboard.tsx

Main dashboard component that:
- Fetches data from the Research Network API
- Displays project cards with expandable details
- Shows lab member overview
- Provides summary statistics

## API Configuration

By default, the component connects to `http://localhost:8000`. To change this:

```bash
REACT_APP_API_URL=http://your-api-url:8000 npm start
```

## Features

- **Project View**: Browse all research projects with status indicators
- **Member Management**: View lab members and their roles
- **Experiment Tracking**: See experiments linked to each project
- **Paper Integration**: View paper counts per project
- **Interactive**: Click projects to expand and view details

## Future Enhancements

This is a minimal entry point. Future development could include:
- Paper search interface
- Experiment creation forms
- Member permission management
- Data visualization (charts, graphs)
- Real-time updates
- Authentication integration
