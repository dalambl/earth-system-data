# Website design refresh

## Result

The local forecast viewer now uses a restrained, documentation-oriented visual
system: white pages, a thin bordered header, serif headings, neutral borders,
and one blue interaction colour. It keeps the existing forecast data and
selection flow while making the hierarchy and map comparisons easier to scan.

## Design decisions

- The page width is limited to 1240 px, giving maps room without the dashboard
  feeling like a full-width control panel.
- Navigation is plain text with a simple current-section underline. Forecast
  controls are grouped in pale panels with square, form-like states instead of
  decorative pills.
- The redundant issue-month link list is visually suppressed in favour of the
  existing select control. All valid-month and map-view choices remain visible.
- Map and source cards use quiet borders and a small top rule; unavailable
  sources remain legible without competing with installed maps.
- At 850 px, map cards move to one column. At 600 px, every forecast choice is
  full width for comfortable touch targets.

## Validation

Playwright checks covered North America forecasts, Europe forecasts, the source
catalogue, and a 390 px viewport. The responsive layout showed no horizontal
overflow, all expected controls and source cards remained present in the
accessibility snapshot, and the final preview reported no browser console
errors.
