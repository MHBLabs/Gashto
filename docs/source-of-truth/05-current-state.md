# 05 · Current State

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](04-core-principles.md) · [Next](06-system-architecture.md)

**Local observation, 2026-12-19.** Search has 121 eligible locations under the default visibility predicate. There are zero slot rows and zero reservation rows. A booking demo needs isolated fixtures or authorized inventory. See [quality counts](13-data-quality-provenance.md).

| Area | Evidence level | What is available |
|---|---|---|
| [Accounts](../../backend/core/accounts/urls.py) | PARTIAL | Registration, password login, OTP, recovery and profile. External delivery unverified |
| [Discovery](../../backend/core/search/views.py) | IMPLEMENTED | Approved locations, filters and duplicate suppression |
| [Events](../../backend/core/events/views.py) and [ratings](../../backend/core/ratings/views.py) | IMPLEMENTED | Author changes, joining and user reviews |
| [Plans](../../backend/core/plans/views.py) and [saves](../../backend/core/saved/views.py) | IMPLEMENTED | Ordered stops, visibility, estimates and private bookmarks |
| [Travelogues](../../backend/core/travelogues/views.py) | IMPLEMENTED | Photos, target selection and reporting |
| [Business](../../backend/core/businesses/views.py) | IMPLEMENTED | Applications, claims and owned locations |
| [Reservations](../../backend/core/reservations/services.py) | IMPLEMENTED | Holds, transitions, history, messages and expiry |
| [Notifications](../../backend/core/notifications/views.py) | PARTIAL | In-app API exists. Scheduled dispatch requires working jobs |

Local Compose had stopped job services and Grafana at inspection. Production status is UNKNOWN. [Historical tests](19-testing-validation.md) do not establish current deployment health.
