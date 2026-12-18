# 29 · Document Maintenance

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](28-next-development-steps.md)

The official reference language is English. Maintain the [entry point](../../SOURCE_OF_TRUTH.md) and the affected chapter in the same change as behavior. Keep the existing specialized guides as detailed evidence. Link them rather than duplicating long commands or logs.

| Change | Chapters to revisit |
|---|---|
| Endpoint or permission | 05, 14–18 and 19 |
| Schema, import or moderation | 10–14, 19 and 20 |
| Runtime or dependency | 06–09, 17, 20 and 25 |
| Decision or milestone | 21–24, 26 and 28 |
| Agent workflow | 26–29 and AGENTS.md |

## Evidence vocabulary

- **VERIFIED** means directly observed with a date, scope and reproducible check. **TESTED** means a named test has a recorded result for a particular environment.
- **IMPLEMENTED** means a reachable code path exists. **PARTIAL** identifies missing work. **UNKNOWN** means evidence is insufficient.
- **PROPOSED** is a suggestion. **PLANNED** needs an approved decision. **BLOCKED** needs a named obstacle and condition for removal. **DEPRECATED** marks a superseded behavior.

When sources disagree, preserve both observations with dates. Use code and tests for implemented behavior, the target environment for runtime state and approved decisions for intent. Avoid inferring deployment from a merge.

Before handoff, check links, headings, Mermaid rendering, whitespace and sensitive content. Record what could not be verified. Retain dated historical results when replacing a current snapshot. Update the baseline only after comparing the relevant code and runtime.
