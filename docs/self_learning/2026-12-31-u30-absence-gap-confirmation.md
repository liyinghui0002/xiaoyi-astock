# U30 absence marker must not retire an unconfirmed source gap (2026-12-31)

## Finding
A prior `not_observed_due_to_source_coverage_gap` marker could be retired immediately on the first later date with complete source coverage. That would treat an unconfirmed gap period as though it had already been one confirmed absence cycle.

## Correction
- Only a prior `not_present_in_current_public_outputs` marker can be retired on a later distinct date with complete source coverage.
- If the prior marker was unconfirmed due to a source gap, the first later complete date must emit a confirmed absence marker; retirement can happen only on the following distinct complete date.

## Regression
Source gap -> first complete empty output -> confirmed absence marker -> next distinct complete empty output -> retirement.
