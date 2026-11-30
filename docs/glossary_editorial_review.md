# G1 — Editorial review notes (not a validation dataset)

## Provenance
- Extracted the exact 64 model terms from `tables/representative_terms_ranked.csv` (8 topics × 8 terms).
- Selected 25 to define; ordinary terms were omitted for brevity.
- Created `glossary.html` and `tables/glossary_selected_terms.csv` with unchanged model-token spellings and topic IDs.
- Created `tables/top_term_coverage_audit.csv` so every term in the thesis table remains traceable.
- No glossary entry should be interpreted as an independently checked sense across all 1,361 threads.

## Critical review before final publication
1. **`ed` (Topic 0):** In medication discussions ED often means “every day”, but may mean erectile dysfunction or other things. Inspect only locally retained anonymised context to decide whether to refine. Do not publish post text or source URLs.
2. **`medium`, `class` (Topic 2):** no reliable sense from one-word model vocabulary. `class` could be dental malocclusion classification; this is deliberately not stated as a fact in the public page.
3. **`curls` (Topic 3):** context is required (for example exercise versus other usage).
4. **`matrix` (Topic 7):** could concern extracellular matrix, but avoid assuming it from a unigram.
5. **`cutecel`, `ogre` (Topic 1):** community archetypes with fluid, potentially derogatory or valorising usage; avoid clinical or biological essentialism.
6. **`esr`, `dimo`, `angularity` (Topic 6):** used within informal appearance rating systems, not validated measurements of human worth or attractiveness.
7. Optional: check `rates`, `data` and `curve` before expanding their descriptions.

## Citations and ethical safeguards
The public glossary includes only links to external explanatory reports and institutional resources. It does not disclose forum author identifiers, thread-level data, URLs of sampled threads or verbatim examples. It includes a caveat about unsafe interventions such as bonesmashing. Contextual external resources:
- https://www.counterharm.com/research/the-looks-trap/appendix
- https://www.aad.org/member/clinical-quality/clinical-care/emerging-diseases/viral-trends/looksmaxxing
- https://www.fda.gov/drugs/postmarket-drug-safety-information-patients-and-providers/isotretinoin-capsule-information
- https://www.gq.com/story/inside-the-psl-scale-the-looksmaxxer-rating-system

## Suggested final thesis cross-reference (if relevant)
“Selected community-specific and technical expressions appearing among the representative topic terms are explained in Supplementary Glossary G1 (online appendix).”
This sentence is not inserted into the manuscript.
