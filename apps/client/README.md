# Next.js Frontend Starter

This is the Next.js frontend part of the FastAPI + Next.js Organization Starter boilerplate.

## 🚀 Tech Stack

- **Framework:** Next.js (React)
- **Styling:** TailwindCSS
- **Language:** TypeScript
- **Features:** Authentication UI, Protected Routes, Platform Admin Dashboard

## 💻 Running locally

If you want to run only the frontend directly (bypassing Nginx and Docker):

```bash
cd apps/client
npm install
npm run dev
```

Visit `http://localhost:3000`.

## 📁 Structure

```text
app/
├── api/            # Next.js API routes (mainly proxying auth)
├── dashboard/      # Protected dashboard pages
├── login/          # User login
├── signup/         # User registration
├── platform-admin/ # Admin specific pages
└── layout.tsx      # Root layout
components/         # Reusable UI components
contexts/           # React contexts (e.g. AuthContext)
lib/                # Utility functions and API clients
```
