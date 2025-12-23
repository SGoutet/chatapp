# Chat App Frontend

A React + TypeScript + Material-UI frontend for the Chat App.

## Prerequisites

- Node.js 18+
- npm or yarn

## Setup

1. Install dependencies:
```bash
npm install
```

2. Start the development server:
```bash
npm run dev
```

The app will be available at `http://localhost:5173`

## Build

To build for production:
```bash
npm run build
```

To preview production build:
```bash
npm run preview
```

## Features

- User authentication (login/register)
- Password reset
- Real-time chat interface
- Multiple contact selection
- Message status management (read, unread, todo, done)
- Modern Material-UI design
- Responsive layout

## Project Structure

```
frontend/
├── src/
│   ├── components/      # Reusable components
│   ├── contexts/        # React contexts (Auth)
│   ├── pages/          # Page components
│   ├── App.tsx         # Main app component
│   └── main.tsx        # Entry point
├── index.html
├── package.json
├── vite.config.ts
└── tsconfig.json
```

