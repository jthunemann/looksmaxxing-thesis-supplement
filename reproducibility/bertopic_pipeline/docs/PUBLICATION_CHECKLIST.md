# Release checklist — use before merging

- [ ] Run synthetic suite and static scanner from the final repo folder.
- [ ] Run the 29-check audit against saved files privately, **without** making
      the CSVs, embeddings, source IDs or thread URLs public.
- [ ] Confirm files staged are only under `reproducibility/bertopic_pipeline/`.
- [ ] Inspect each file for actual forum material, URLs, IDs, secrets, cookies,
      data exports and environment-specific access tokens.
- [ ] Confirm the historical and new/optional model code are distinguished.
- [ ] Compare the final README with the thesis Methods and existing supplement.
- [ ] Keep original source datasets and embeddings outside version control.
- [ ] Update manuscript references to supplement only after reviewing the site.
- [ ] Do not attribute any unverified collection date to an ethics approval.
- [ ] Confirm there is a human-reviewed PR and no accidental website edits.
