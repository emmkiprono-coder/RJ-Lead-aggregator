# Lead Aggregator Dashboard

Property owner lead aggregation system with AI-powered skip tracing for Fort Myers, FL (Lee County).

## Features

- **15 property leads** with scoring (0-100), explainable reasons
- **AI Skip Trace Agent** powered by Claude API + web search
- Finds phone numbers, addresses, emails, social media from public sources
- Batch skip tracing for multiple leads
- Filters: property type, absentee owners, minimum score, search
- Analytics: score distribution, property types, top portfolio owners
- CAN-SPAM / TCPA compliance built in

## Tech Stack

- React 18 + Vite
- Claude API (Sonnet 4) with web search tool for skip tracing
- Deployed on Vercel

## Run Locally

```bash
npm install
npm run dev
```

Open http://localhost:5173

## Deploy to Vercel

```bash
npx vercel
```

Or connect this repo to Vercel for auto-deploy on push.

## How Skip Tracing Works

1. Click any lead row to open detail panel
2. Click "Run Skip Trace" button
3. AI agent searches: FL Sunbiz, LinkedIn, business directories, public records
4. Results show with confidence scores and source attribution
5. Results are cached for the session

## Data Sources

- Lee County Property Appraiser (parcel data)
- FL Division of Corporations (Sunbiz)
- Public web sources via Claude web search
