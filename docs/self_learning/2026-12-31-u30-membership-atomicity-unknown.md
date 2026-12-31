# U30 membership atomicity and collection-time unknown preservation (2026-12-31)

## Finding
The first atomicity summary converted a missing `snapshot_atomic` field to boolean false, conflating unknown with explicitly non-atomic. It also treated any non-empty `collected_at` string as a valid timestamp.

## Correction
- Preserve snapshot_atomic as true/false/null.
- Classify aggregate atomicity as verified per-board atomic, explicitly non-atomic, or unknown.
- Parse collection timestamps with the existing timezone-aware timestamp parser; missing, naive, or invalid values remain unknown.
- Cross-board atomicity remains false regardless of individual-board flags because no shared cross-board snapshot token is available.

## Regression
- Missing atomicity remains `snapshot_atomicity_unknown`.
- Invalid/naive collection timestamps remain `collection_timestamp_missing_or_invalid`.
- Explicit false and different valid collection times remain separately represented.
