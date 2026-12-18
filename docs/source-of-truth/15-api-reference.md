# 15 · API Reference

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](14-domain-business-rules.md) · [Next](16-frontend-ux.md)

Use [Django routes](../../backend/core/core/urls.py) and the [specialist contract](../API.md). With the local stack running, inspect [OpenAPI](http://127.0.0.1:8088/api/schema/) or [Swagger](http://127.0.0.1:8088/api/docs/). Paths below are relative to /api/ and retain trailing slashes.

| Family | Methods and purpose |
|---|---|
| csrf/, session/, profile/ | GET bootstrap and identity. PATCH profile fields |
| register/, login/, otp/request/, otp/verify/, token/refresh/, logout/ | POST account actions with cookies and CSRF |
| search/categories/, search/subcategories/, search/locations/ | GET lists and details. Filter places by q, city, category, budget or time |
| events/events/, ratings/ratings/ | Read and author content. POST events/events/{id}/join/ for attendance |
| plans/, travelogues/, saved/ | Manage content and private bookmarks. Use mine=1 where supported |
| businesses/, business/locations/, business/claims/ | Submit and track business, place and ownership applications |
| reservation-settings/{location_id}/, slots/ | GET or PUT policy, list availability, POST slots and PATCH capacity |
| reservations/ | POST booking, GET personal list or manage=1. Use detail actions transition/ and messages/ |
| notifications/ | GET unread/ or POST {id}/read/ and read-all/ |
| media/{kind}/{pk}/ | Controlled retrieval by kind and record |

Lists use count, next, previous and results. Default page size 20, maximum 100. Dates use YYYY-MM-DD and local times HH:MM. Null means unknown and zero means free.

For a synthetic example, POST reservations/ with `{"location":12,"slot":42,"guests":2}`, X-CSRFToken and a unique Idempotency-Key. Use either location or event. Repeat an ambiguous network attempt with identical data and key. Refresh availability after 409. Distinguish invalid data (400), session (401), permission or CSRF (403), unavailable record (404), size (413) and throttling (429).
