# 08 · Repository Structure

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](07-technology-stack.md) · [Next](09-infrastructure.md)

Paths are relative to the repository root. Start a vertical change at the route and trace it through permissions, serialization, persistence and tests.

| Path | Responsibility |
|---|---|
| [backend/core](../../backend/core) | Django project root, manage.py, health, monitoring and transfer utilities |
| [core](../../backend/core/core) | Settings, root URLs, WSGI, ASGI and Celery app |
| [accounts](../../backend/core/accounts) / [common](../../backend/core/common) | Identity, reusable fields, permissions and media access |
| [search](../../backend/core/search) / [businesses](../../backend/core/businesses) | Location catalog, source reconciliation, ownership and moderation |
| [events](../../backend/core/events) / [ratings](../../backend/core/ratings) | Participation and feedback |
| [plans](../../backend/core/plans) / [saved](../../backend/core/saved) | Itineraries and private references |
| [reservations](../../backend/core/reservations) / [notifications](../../backend/core/notifications) | Capacity, history, messages and delivery |
| [travelogues](../../backend/core/travelogues) | Experience posts, photos and reports |
| [frontend/src](../../frontend/src) | App routes, pages, components, context, types and request services |
| [infrastructure](../../infrastructure) | Database initialization, HTTPS, backup scripts and monitoring |
| [scripts](../../scripts) | Setup, snapshots, load checks, verification and deployment |
| [e2e](../../e2e) / [workflows](../../.github/workflows) | Browser journeys and automation |
| [docs](..) | Specialized guides and this reference |

Compose files live at the root. Local secrets, media, databases, exports and dependency directories are runtime inputs. Keep them out of source control and examples.
