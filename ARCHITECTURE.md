# Architecture

```
React web app ──REST / SSE──► FastAPI ─┬─ routes/          auth, commerce, chat
                                       ├─ agent/genie      LLM loop ──MCP over HTTP──┐
Claude / Cursor / Inspector ──MCP──────┴─ mcp_server (/mcp) ◄────────────────────────┘
                                             │
                                       services/  catalog · orders · safety ──► MongoDB
```

REST and MCP are thin layers over `services/`, so a rule exists once.

Collections: `users`, `sessions` (hashed tokens), `restaurants`, `dishes`, `carts` (one per user), `confirmations`,
`orders`, `chats`. Cart, confirmation, order and chat queries are always filtered by user id.

## Why the confirmation id lives in code
A prompt is a request; a model can ignore it, or be talked out of it by injected text. `place_order` checks the
database: the id belongs to this user, is unused, unexpired, and matches a fingerprint of the previewed cart and
address. It is claimed atomically, so it works once. All safety rules are re-checked at placement.

## Guardrails
| Risk | Enforced by |
|---|---|
| Allergen / diet | `services/safety.py` at search, menu, add, preview, place. Missing data is refused |
| Budget | add, preview, place. Only the user's words raise it in Genie |
| Above ₹2,000 | server flag; Genie needs two separate "yes" messages |
| Order without "yes" | the model is never given `place_order`; the host calls it |
| Unrequested cancel | runs only if the user's message says cancel |
| Injected restaurant text | descriptions never leave the server through MCP; instruction-like names are withheld; and the rules above do not depend on the model |

Stated limits can only tighten diet and allergens, never loosen the profile.

## Ask or act
Act when there is a food signal (dish, cuisine, taste, price). Ask one question when there is none, or when an edit
could mean two cart items. This part is prompt behaviour, so evals measure it; safety does not rely on it.

## Delivery ETA
`prep time + haversine distance / 20 km/h`. A cart uses its slowest dish. Without saved coordinates the user is
placed at the centre of their city's restaurants.

## Trade-offs
- Status derived from timestamps instead of a background worker: survives restarts.
- Search scans a city's restaurants in Python: fine for 3,000 dishes, not for millions.
- Stateless MCP with JSON responses: simple to deploy, no server-initiated messages.

## One eval failure and what changed
Fill in from your first real eval run.
