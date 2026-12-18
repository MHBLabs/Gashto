# 11 · Data Sources

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](10-database-architecture.md) · [Next](12-data-pipeline.md)

The source ledger below comes from grouping private provenance by source family in local PostgreSQL on 2026-12-19. Counts refer to origin rows, including duplicates. They do not measure unique venues or continued access to inputs.

| Source family | Rows | State and interpretation |
|---|---:|---|
| Gashto-DRF | 125 | Current catalog origin |
| Gashto_2 | 297 | Historical SQLite import with category joins |
| Gashto_MVP | 11 | Historical places and category links |
| Gashto_MVP_V1 | 1 | Separate prototype origin with duplicate handling |
| Map | 2,059 | Historical XLSX exports grouped across files |
| Gashto and Gashto_3_cursor | 0 recorded | Guarded inputs. Unexpected venue tables or populated legacy data stop import |

[Source readers](../../backend/core/search/sources.py) open immutable SQLite files and read-only workbooks. A missing export set blocks reconciliation. Present availability of sibling inputs was not tested. No external live feed was established by this inspection.

**Active application input.** [Business submissions](../../backend/core/businesses/views.py) and moderation can change current locations independently of the import ledger. **Proposed.** Before adding a feed, document usage rights, update frequency, identity key, deletion handling and the party responsible for correction. Keep file names, contact details and raw payloads private.
