# Retrieval error analysis

The mismatch analysis uses the saved original 100-image benchmark results.
The later exploratory queries used the local collection, which the final audit
confirmed contains 105 images including five city-lights demonstration downloads.
They are not a rerun of the historical benchmark. This analysis does not change CLIP,
the search algorithm, the benchmark, the images or the Milvus database.
Collection classes are weak reference labels. They are not verified ground
truth.

## Class-query mismatches at K=5

The original benchmark contains nine results whose manifest class differs from
the query class. All five unique files behind these nine rows were inspected
from their image pixels.

| Query | Rank | Retrieved collection class | Cosine similarity | Relative image path | Pixel-based assessment |
|---|---:|---|---:|---|---|
| Beach | 4 | Snowy mountain | 0.235498 | `804047c8-0342-458c-bf86-4704ea2b97dc.jpg` | Ocean waves and white foam, but no visible shoreline. Related to Beach; full relevance depends on the review policy. |
| Cat | 3 | Bicycle | 0.246258 | `455557db-4ee5-4c9b-9a3e-40ec1c852b17.jpg` | A bicycle with no visible cat. Genuine irrelevant retrieval. |
| Chair | 4 | Guitar | 0.248301 | `fcdc1325-082d-4966-83ea-44e7d2acc59d.jpg` | A close-up guitar with no visible chair. Genuine irrelevant retrieval. |
| Coffee cup | 4 | Guitar | 0.235062 | `fcdc1325-082d-4966-83ea-44e7d2acc59d.jpg` | The same guitar with no visible coffee cup. Genuine irrelevant retrieval. |
| Desert | 2 | Beach | 0.262568 | `571746f2-f956-4f85-a882-5d9b9e60ca84.jpg` | A sandy tropical beach with shallow water. Not a desert, but sand gives real visual overlap. |
| Desert | 4 | Snowy mountain | 0.231471 | `804047c8-0342-458c-bf86-4704ea2b97dc.jpg` | Ocean waves, not a desert. Genuine irrelevant retrieval for this query. |
| Desert | 5 | Guitar | 0.230735 | `fcdc1325-082d-4966-83ea-44e7d2acc59d.jpg` | A guitar, not a desert. Genuine irrelevant retrieval. |
| Snowy mountain | 4 | Beach | 0.253788 | `571746f2-f956-4f85-a882-5d9b9e60ca84.jpg` | A sandy beach with no visible snow or mountain. Genuine irrelevant retrieval. |
| Snowy mountain | 5 | Golden retriever | 0.252905 | `6a712719-b02e-45d1-b19c-4f77ba54df02.jpg` | A dog in deep snow. Partly relevant to “snowy,” but no mountain is visible. |

The most important label-quality example is
`804047c8-0342-458c-bf86-4704ea2b97dc.jpg`. The pixels show ocean waves, and
its Openverse title describes “waves as snowy mountains.” It was collected for
Snowy mountain, so the strict class metric marks its Beach retrieval wrong even
though it has visual overlap with Beach. This confirms a noisy Snowy mountain
reference label; treating the Beach match as fully relevant remains a reviewer
judgment. Weak labels can disagree with semantic relevance.

The other cross-label results do not all have this explanation. The bicycle and
guitar results are visibly unrelated to their queries. The beach/desert and
snow/dog examples have partial visual overlap, but they do not fully satisfy the
strict query class.

## Penguin phrasing diagnostic

The six queries below were run together with one cached CLIP model load and one
standalone Milvus worker. Streamlit was stopped first. These are exploratory
queries and do not replace or change the original benchmark.

| Query | Rank 1 | Rank 2 | Rank 3 |
|---|---|---|---|
| Penguin | Penguin (0.319981) | Penguin (0.279580) | Penguin (0.276592) |
| A black and white bird | Penguin (0.253076) | Penguin (0.247244) | Penguin (0.237458) |
| A bird standing on ice | Penguin (0.301797) | Penguin (0.279100) | Penguin (0.261740) |
| A bird that cannot fly | Bicycle (0.235449) | Penguin (0.229015) | Butterfly (0.226443) |
| A black and white penguin | Penguin (0.323032) | Penguin (0.294646) | Penguin (0.288939) |
| A black and white bird that cannot fly | Butterfly (0.240967) | Desert (0.240418) | Penguin (0.239426) |

Pixel inspection confirmed that the Penguin-labelled diagnostic results show
penguins. It also confirmed that the three unique non-Penguin files returned
across the two “cannot fly” queries are a bicycle, a butterfly and a dark
monochrome landscape collected as Desert.

### What this suggests

Confirmed: direct object wording and visible descriptions such as “black and
white bird” or “bird standing on ice” retrieved Penguin images consistently in
this small collection. Adding “cannot fly” changed the ranking and reduced the
scores. The original long query returned one Penguin image and two non-Penguin
images. Separately, the supplied manual judgement for that result set is 1/3.

Hypothesis: CLIP may represent visible words more reliably than an abstract
capability or negation such as “cannot fly.” The six-query diagnostic supports
that explanation, but it does not prove the cause. Query length, word
interaction and the small candidate collection may also matter.

Exact ranks, paths and scores are in
[`penguin_query_diagnostics.csv`](../evaluation-results/penguin_query_diagnostics.csv).

## Manual natural-language judgments

The supplied manual review is preserved in
[`manual_natural_language_judgments.csv`](../evaluation-results/manual_natural_language_judgments.csv).
It stores one aggregate relevant count for each top-three result set. It does
not invent rank-level labels. The total is 28 relevant images out of 30, with
mean Precision@3 of 93.3%.

## What we can and cannot conclude

- We can identify individual false positives and weak-label false negatives in
  this collection.
- We can show that the tested Penguin queries are sensitive to wording.
- We cannot measure general production quality from only 100 images and six
  diagnostic phrasings.
- We cannot prove why CLIP produced a ranking from these examples alone.
- Cosine scores rank this collection; they are not probabilities or fixed
  confidence levels.

All mismatch and diagnostic files were available for pixel inspection. No
image remains blocked on manual visual access. A reviewer may still choose a
different relevance policy for partly related results such as a dog in snow.
