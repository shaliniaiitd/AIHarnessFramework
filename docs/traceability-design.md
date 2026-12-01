# US-04 Traceability Strategy

## Purpose

US-04 maps discovered requirements to repository artifacts that provide evidence
or validation. The v0.5.0 implementation will remain deterministic and
auditable: it will not depend on an LLM or sentient-style inference.

## Mapping Pipeline

The v0.5.0 implementation should use two mechanisms:

```text
Rule-based matching
        +
Embedding similarity
        |
        v
Combined traceability links
        |
        v
LLM-assisted matching (future)
```

Keywords will not be an independent matching mechanism. They may provide an
explainability layer by identifying shared terms in the stored evidence, but
embedding similarity will perform the semantic ranking. LLM-assisted matching
is deferred until baseline behavior and report schemas are stable.

## Link Semantics

A link is an asserted relationship between one requirement ID and one artifact
ID. Each link contains:

- `requirement_id`: the requirement record being mapped.
- `artifact_id`: the discovered artifact being mapped.
- `confidence`: a score from 0.0 to 1.0 representing mapping strength.
- `mapping_method`: `rule_based` or `embedding`.
- `evidence`: a short, human-readable explanation of why the link was created.

Example:

```json
{
  "requirement_id": "US-04",
  "artifact_id": "TEST-12",
  "confidence": 0.92,
  "mapping_method": "rule_based",
  "evidence": "Requirement ID US-04 found in test name"
}
```

A link should include only plausible mappings. The system should return explicit
no-link or low-confidence results rather than forcing every requirement onto an
artifact. Thresholds and candidate limits must be configuration values, not
hidden constants.

## Proposed v0.5.0 Algorithm

1. Normalize requirement text and artifact text by lowercasing and removing
   repository noise such as generated paths, timestamps, and source-control files.
2. Apply exact rules for stable identifiers: requirement IDs in titles or paths,
   acceptance-criteria references, test names, and filenames containing a story
   identifier. Store the matched identifier or reference as evidence.
3. Generate candidate pairs through embedding similarity. Embeddings represent
   the requirement text, acceptance criteria, artifact path, and relevant artifact
   summary where available.
4. Combine deterministic and similarity signals into one confidence score. Rules
   may confirm a pair; embeddings rank semantically similar candidates.
   Shared keywords may be included in evidence for explainability, but do not
   create a separate scoring mechanism or mapping method.
5. Rank candidate links, apply a minimum confidence threshold, and deduplicate
   repeated evidence for the same requirement/artifact pair.

## Reliability and Review

The report must distinguish method, confidence, and evidence so users can inspect
why a mapping was made. Rule-based matches should receive high confidence only when
an identifier or source reference is explicit. Embedding matches remain
suggestions unless corroborated and should use a configurable threshold.

Unknown, malformed, or missing IDs must not create a traceability link. The
implementation should also make no-embedding and no-eligible-artifact cases
explicit rather than reporting misleading matches.
