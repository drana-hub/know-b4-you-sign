# 0019 — Public demo: serverless hosting, daily limits, nothing stored

Status: Accepted · 30 December 2026

## Context
Anyone should be able to try the app from the portfolio. That raises three
questions: where it runs, who pays when strangers use it, and what happens to
the contracts they paste.

## Decisions
1. **Hosting: Vercel for both parts.** The Next.js site and the FastAPI service
   are two projects from one repository. Postgres stays on Neon. Both run in
   Oregon (`pdx1`), next to the database.
2. **Cost: daily limits.** 3 analyses per visitor and 20 in total per day, counted
   in Postgres before any model call. If the counter fails, no analysis runs.
3. **Privacy: save nothing.** Public mode never writes a contract or a result, and
   the history routes return 404.

The service also asks for a secret token that only our Next.js server knows.
Without it, anyone who found the service address could avoid the website.

## Alternatives considered
- **A Docker container on a small host.** Portable, and closer to what many
  companies run. It needs a server to look after and may cost money each month.
- **Everything on Cloudflare.** One provider, but the Python service would need
  real changes.
- **Sign-in with limits per account.** Much harder to abuse, but many visitors
  would leave, and we would hold personal data.
- **Recorded demo only.** No cost, but not live. We offer it next to the live app.
- **Saving scores without text, or a private history.** Useful later. A private
  history needs sign-in and deletion rules first.

## Trade-offs
- The first request after a quiet spell is slower (a cold start).
- One person with many IP addresses can use up the 20 places. The bill stays
  capped, but other visitors are turned away until the next day.
- A failed analysis still uses one place, because it may have cost money.

## When to change this
Add sign-in when real users need history. Move to containers when requests need
longer than 300 seconds, or traffic is steady enough that a server costs less.
