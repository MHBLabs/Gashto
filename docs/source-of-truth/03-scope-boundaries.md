# 03 · Scope & Boundaries

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](02-vision-mission.md) · [Next](04-core-principles.md)

| Boundary | Included in the code | Open decision |
|---|---|---|
| Discovery | Places, categories, events, time and budget filters | Geography, freshness policy and minimum catalog depth |
| Planning | Ordered stops, budget estimates, public or private plans, private saves | Whether manual planning solves the pilot problem |
| Community | Event participation, ratings, travelogues, reports | Moderation staffing and support hours |
| Supply | Business approval, ownership claims, policies, slots, bookings and messages | Which operators can fulfill requests |

**Proposed launch boundary.** Start with one city and a curated collection. Show reservation options only where operators maintain inventory. A discovery pilot can proceed independently of a booking pilot if its invitation accurately describes the available features.

No native app, swipe recommender, automatic itinerary generation, payment settlement or subscription contract was identified in the [web routes](../../frontend/src/App.tsx) or [server routes](../../backend/core/core/urls.py). Legacy commission and subscription ideas require pricing, cancellation and settlement decisions. No launch date or quota is assumed.
