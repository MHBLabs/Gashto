# 16 · Frontend & UX

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](15-api-reference.md) · [Next](17-background-services.md)

[React routing](../../frontend/src/App.tsx) separates public discovery from authenticated actions. Server-side ownership checks remain authoritative.

| User | Route sequence | Expected outcome |
|---|---|---|
| Visitor | /search → /places/:id or /events/:id | Compare cost, venue and timing |
| New member | /register → /verify → /dashboard | Complete verification in the same browser |
| Organizer | /plans/new → /plans/:id → /plans/:id/edit | Set party size, order stops and choose visibility |
| Returning visitor | /saved → /book → /reservations/:id | Revisit a target and distinguish a hold from confirmation |
| Author | /create-event or /travelogues/new | Publish and edit owned content |
| Operator | /business → /business/slots → /business/reservations | Supply inventory and respond to requests |

[HTML](../../frontend/index.html) uses Persian and RTL. [Base CSS](../../frontend/src/index.css) uses Vazirmatn Variable, Tahoma fallback and 1.75 line height. Text #24223c, background #f7f7fc, accent #5940b2, muted #65657b, border #dedeea, lavender #efebff and teal #086760 define the current palette.

Review [layout](../../frontend/src/App.css) around 570px and 850px. Exercise long Persian titles, keyboard navigation, empty and loading states, reduced motion, unknown prices, offline retries and capacity conflicts. These checks are proposed for the next UI review. [Browser journeys](../../e2e/journeys.spec.cjs) provide a starting point.
