# CFSv2 issue indexing

## What changed

CFSv2 E3 products are built from a ten-day initialization window. The catalog
previously assigned a window that crossed a calendar-month boundary to the
month of its first initialization. For example, the `20260723 - 20260801` E3
anomaly product was indexed as the July issue even though its latest member
was initialized in August. Its August mean-anomaly maps therefore appeared
separate from CPC's August-issued, September probability maps.

The CFSv2 adapter now assigns the issue month from the latest initialization in
the window. The same example is indexed as issue `2026-08`, with valid months
August 2026 through January 2027. The current CPC probability product is also
issue `2026-08` and valid September 2026, so the two products now appear under
one issue month while retaining their different valid-month coverage.

The forecast dashboard now explains the variable selector, issue month, and
valid month directly above their controls. It also states that probability
products may cover only the next calendar month.

A browser review of anomaly, probability, and prior-issue states found that
the explanation text inherited the rounded control-pill styling. The selector
styles now apply only to direct navigation items, leaving the explanatory text
plain and clearly separate from the clickable controls.

## Verification

The retained CFSv2 anomaly file reports initialization
`20260723 - 20260801`, valid months August 2026 through January 2027, and the
1991–2020 climatology. Unit tests cover the new cross-month indexing rule and
the dashboard copy. Ruff, ty, and pytest pass.
