# 28 · Next Development Steps

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](27-ai-development-guidelines.md) · [Next](29-document-maintenance.md)

Start with the local baseline. The sequence below is proposed and can be split across engineering, operations and product.

| Order | Work and prerequisite | Definition of done |
|---|---|---|
| 1 | Recheck Compose with the monitoring overlay. Inspect exit reasons and resource pressure privately | Cause recorded or bounded, authorized remediation applied, two job cycles and dashboard access demonstrated |
| 2 | In parallel, choose pilot city, categories, support owner and booking scope | Written scope with explicit inclusion and exclusion rules |
| 3 | Reproduce [catalog counts](13-data-quality-provenance.md), then curate the selected subset | No known synthetic entries in the subset. Each listing has a review record and price unit |
| 4 | Provision target delivery, HTTPS and recovery checks | Registration, resend, expiry, recovery, backup restore and alerts demonstrated with authorized test accounts |
| 5 | Run the [test matrix](19-testing-validation.md) and exercise the mobile planning journey | Record independent discovery, plan creation and public sharing outcomes |
| 6 | If bookings are enabled, onboard operators and test competing requests for the last seats | One allocation, safe retry, correct cancellation count, visible manager response and expiry |
| 7 | Approve a privacy-reviewed measurement plan before invitations | Pilot results can be interpreted with denominators and follow-up windows |

**First engineering ticket.** Investigate the stopped worker and beat without changing booking logic. Refresh status first. Exit 137 alone is insufficient to identify an out-of-memory event. Record findings in the operating guide and refresh this snapshot after verification.
