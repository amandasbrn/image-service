# Submission readiness audit

Audited 9 December 2026 (Australia/Sydney), against local HEAD
`10600088fe98e36710fe5f0827043e1fe4cbffc3` plus the pending documentation,
screenshots and Part B/C evidence. **Verdict: ready with documented limitations.**
The application works; the author still needs to review publication artifacts,
commit/push the approved files and check the rendered GitHub page. Nothing was
committed, pushed, submitted or permission-changed by this audit.

Submission URL: **https://github.com/amandasbrn/image-service**.
The Git remote is verified, but repository visibility and individual collaborator
access were not independently verifiable in this environment: the local `gh`
client is configured for an unavailable enterprise GitHub host. Before
submission, verify whether this repository is public. If it is private, grant
access to **@Pararawendy** and **@davidsirait**. No permissions were inspected or
changed by this audit.

## Requirement-to-evidence checklist

Verified means supported by source, saved artifacts or an executed check;
it does not mean every possible failure case was tested.

| Requirement | Status | Evidence |
|---|---|---|
| Java Spring Boot fetcher using Openverse | Verified | `ImageService.java`, `pom.xml`; Part C live downloads |
| Local image storage | Verified | `DatasetManifest.java`, `downloads/`; current file/hash audit |
| At least 20 collection classes | Verified | Historical validation CSV has 20 classes, five references each; current manifest has 21 |
| REST control of fetching | Verified | `ImageController.java`: `POST /images/download`, `GET /status`; controller tests and Part C |
| Timeout, failed-download and rate-limit handling | Partially verified | Source sets 5s connect/30s read timeouts, at most three attempts, exponential delay, numeric Retry-After and 429/5xx handling. Invalid-body tests pass; not every retry/timeout branch was dynamically tested |
| Python ingestion | Verified | `index_images.py`; fresh sample inserted four records |
| Image embeddings use pixels only | Verified | `read_image` decodes RGB; `generate_records` calls `encode_images` with pixels; manifest is not read by ingestion/encoding |
| Milvus vector storage and semantic retrieval | Verified | COSINE collection/search in `vector_store.py`; independent `milvus_worker.py`; Part C browser searches |
| Duplicate prevention on repeat ingestion | Verified | Hash-based skipping, unit tests; Part C repeat inserted 0 and skipped 4 |
| Streamlit search and ranked grid | Verified | `app.py` uses query form, Top-K, three columns, paths/scores; six real screenshots and Part C browser check |
| Laptop execution without GPU | Verified | Encoder uses default CPU tensors/model; actual macOS laptop searches succeeded; no CUDA requirement |
| README setup | Verified with limits | Part C fresh checkout plus explicit uncommitted-file overlay; JDK 21 and a clean machine remain untested |
| Architecture/design explanations | Partially verified | Four Mermaid pipelines checked against source; design decisions documented; final GitHub rendering remains manual |
| Actual dataset classes/counts | Verified | Three dataset scopes separated below and in README |
| Real demonstration screenshots | Verified locally | Six PNG files inspected; queries, scores, download counts and empty-query warning match UI functionality |
| Limitations and future improvements | Verified | README scopes weak labels, exact deduplication, small sample, local ownership, external errors and future work |
| Core unit tests | Verified | All 24 tests passed again during this audit |
| Optional semantic evaluation | Verified | `evaluate_search.py`, saved metrics/ranks/timings/validation; five metric tests and preserved manual CSV |
| Part B error analysis | Verified with limits | `error-analysis.md`, nine benchmark mismatch rows, six exploratory queries; observations and hypotheses separated |
| Part C fresh installation | Verified with limits | `fresh-installation-validation.md`; isolated four-image live check, persistence and lock release |
| Publication/privacy/image-use review | Outstanding author review | Screenshots contain third-party images; experimental notebook includes embedded images and personal paths; see hygiene findings |

## Three datasets and integrity

| Scope | Classes | Associations | Unique files | Unique SHA-256 hashes | Indexed embeddings |
|---|---:|---:|---:|---:|---:|
| Historical evaluation | 20 | 100 | 100 | 100 | 100 at benchmark time |
| Current local collection | 21 | 105 | 105 | 105 | 105 now |
| Separate Part C installation | 2 | 4 | 4 | 4 | 4 in its separate database |

Current counts were measured using `dataset_summary.py --include-indexed` with
Streamlit stopped, followed by read-only index record inspection. All 105 index
paths and hashes are unique. There are zero duplicate embeddings, duplicate
associations, missing files, hash mismatches or untracked downloaded images.
All 100 historical references still exist locally with their original hashes
and still have matching path/hash records in the index.

The five additions have collection label `city lights`. Screenshot 03 shows
five downloaded/indexed images and 100 previously indexed images. This supports
the explanation that the expansion happened during demonstration preparation.
The Part C Elephant/Bicycle sample is in a separate temporary checkout and was
not added to the original dataset. No collection, indexing, evaluation, deletion
or reset was performed on the original data during this audit.

## Historical results preserved

All six tracked benchmark CSVs are byte-for-byte identical to HEAD:
`class_metrics.csv`, `class_ranked_results.csv`, `dataset_validation.csv`,
`natural_language_results.csv`, `query_timings.csv`, `performance_summary.csv`.
The pending manual judgments and Penguin diagnostics were also preserved.

Recomputed summaries from existing CSV rows agree with README:

- Original 100-image class benchmark: P@1 100%, P@3 96.7%, P@5/R@5 91%,
  14/20 perfect P@5 classes and nine reference-class mismatches.
- Supplied manual review: 28/30 relevant, mean P@3 93.3%, nine perfect queries.
  Only aggregate judgments are stored; no rank-level judgments were invented.
- Saved pipeline timing: startup 1.678s/0.482s, mean encoding 6.371ms,
  retrieval 1.393ms, warm mean 7.764ms and median 7.353ms. These exclude browser
  rendering and downloading and describe the original 100-image run.

The later Penguin diagnostics used the expanded local collection; they are
exploratory, not replacements for the original benchmark. A fresh Openverse
collection may return different images and scores. README now writes future
evaluations to `evaluation-results/new-run/` to protect the historical CSVs.
No evaluation was run during Parts C or D.

## Latest validation

The following commands ran again in Part D with the activated Python environment:

```bash
./mvnw test
source python/.venv/bin/activate
python -m unittest discover -s scripts -p 'test_*.py' -v
python -m unittest discover -s search-service -p 'test_*.py' -v
git diff --check
git status --short
```

| Suite | Passed | Failures/errors/skips |
|---|---:|---|
| Java | 7 | 0 / 0 / 0 |
| Dataset and evaluation | 11 | 0 / 0 / 0 |
| Python search service | 6 | 0 / 0 / 0 |
| Total | **24** | **0 / 0 / 0** |

Java printed Mockito dynamic-agent/class-sharing warnings. Milvus printed its
timestamp fallback warning. Deliberately invalid test images produced expected
failure messages. Tests used temporary files/databases, mocked responses and
synthetic vectors. The original index was only read for the audit.

Part C tested **JDK 27.0.1.1**, **Python 3.11.15**, macOS 26.6.2 arm64, a fresh
virtual environment and four real downloads. JDK 21 is declared in `pom.xml`
but was unavailable and remains independently unvalidated. Maven, pip and
Hugging Face caches and globally installed runtimes were reused. Windows,
Linux and a completely clean machine were not tested.

The Ctrl+C worker `KeyboardInterrupt` message in Part C did not leave a held
lock: the database reopened and searches persisted. The final worker test and
read-only audit also closed successfully. No cleanup/correctness failure was
observed, so no application change was made for the warning.

## Repository hygiene and documentation review

- Inspected tracked paths and all 88 unique file blobs reachable through local
  Git refs using common token/private-key/secret-assignment and absolute-path
  patterns. No matching credential/private-key patterns were found. This is a
  scoped scan, not a guarantee that arbitrary secrets cannot exist.
- No downloaded collections, database files, virtual environments or truststores
  were found among the inspected tracked/history paths. `.gitignore` correctly
  excludes `downloads/`, `*.db`, `*.db.*`, `.venv/`, `.env*`, `.local/`, caches
  and Maven build output. Private configuration must remain in those ignored
  locations; arbitrary certificate filenames elsewhere are not blanket-ignored.
- `image-service.code-workspace` uses a relative path. Evaluation CSVs use
  relative image filenames and contain no personal filesystem paths in the scan.
- `python/clip_experiment.ipynb`,
  `src/main/java/com/bankmas/image_service/controller/test.ipynb` and
  `image-service.code-workspace` were removed from Git tracking and preserved
  locally. The notebooks contain personal absolute paths, embedded image outputs
  and historical experiments; older commits still contain them because history
  was not rewritten. Review or sanitize them before any future publication.
- The guarded `scripts/maintenance/` utilities remain in the repository and are
  clearly separate from normal execution. The duplicate experiment's directory
  calculation points to `scripts/downloads`, so it is not a supported command.
  Do not run reset/delete utilities for submission validation.
- All six screenshots were inspected locally: no visible credentials, emails
  or personal absolute paths were found. Browser sidebars/profile icon and a
  desktop pet overlay remain visible; optional tighter recapture would improve
  presentation. No screenshot pixels were modified in this audit.
- The image manifest includes BY, BY-SA, BY-NC, BY-NC-SA, BY-ND, BY-NC-ND and PDM
  labels. Screenshots and notebook outputs reproduce some of those images but
  do not visibly provide per-image attribution. Confirm the assignment's image-use
  restrictions and required attribution/sharing terms before public publication.
  Openverse availability alone does not settle that question. No legal clearance
  is claimed by this audit.
- No `.mov` recording is present in the current workspace or Git history at the
  time of this audit. The `*.mov` ignore rule is still present so a future local
  recording cannot be added accidentally. If you have a copy elsewhere, review
  its privacy and image-use terms before publishing it. No broken optional video
  link remains.
- README screenshot placeholders were removed; all six image references and
  local document/CSV links resolve. The repository URL was verified from the Git
  remote. Visibility remains a manual check because the configured GitHub API
  host was unavailable. Commands/endpoints were cross-checked against source
  and Part C.
- Mermaid uses a fenced `flowchart TB`, four balanced subgraphs and standard
  labelled edges; a static syntax/source review found no issue. No Mermaid CLI
  was available, and the pending diagram was not rendered on GitHub. Final
  GitHub diagram and screenshot layout verification remains a manual check.

## Cleanup applied

The following files were removed from Git tracking and remain available locally:

- `image-service.code-workspace` — IDE workspace configuration;
- `python/clip_experiment.ipynb` — historical CLIP experiment with local paths
  and embedded outputs; and
- `src/main/java/com/bankmas/image_service/controller/test.ipynb` — legacy
  controller notebook.

No files were moved. The local `.mov` demonstration recording remains in
`docs/screenshots/` and is ignored by the new `*.mov` rule. Generated downloads,
Milvus databases, Python caches, build output, `.DS_Store` files and virtual
environments remain local and ignored. Git history was not rewritten, so removed
files remain visible in earlier commits.

The final tracked tree keeps the Java application under `src/`, Python search
code under `search-service/`, collection/evaluation tools under `scripts/`,
historical results under `evaluation-results/`, and all Part B/C/D documentation
under `docs/`. No restructuring was needed.

At the end of this cleanup, `git status --short` shows:

```text
 M .gitignore
 M README.md
 M docs/submission-checklist.md
D  image-service.code-workspace
D  python/clip_experiment.ipynb
D  src/main/java/com/bankmas/image_service/controller/test.ipynb
```

No application, dataset, database or benchmark CSV changes are present.

## Author actions before submission

1. Review screenshot/notebook image-use and attribution, personal notebook paths
   and optional video inclusion. Keep the original dataset and database local.
2. Review and commit the final README, audit documents, approved six PNGs and
   the two Part B CSVs. The three local notebook/workspace files are preserved
   but intentionally removed from tracking. Include Part B and Part C reports.
   If you need the optional video, restore or reattach its local copy before
   deciding whether to publish it.
3. Push the reviewed commit yourself, then check README Mermaid, image layout
   and links on GitHub. The current local audit cannot verify an unpublished
   final rendered page.
4. Submit the repository URL above. If switching to private, grant the two
   named assessors access first.

Recommended final commit message:
`docs: finalize assessment evidence, reproducibility checks and submission audit`

No functional blocker was found. Remaining limitations are the publication
review, final rendered-page check, untested JDK 21/other operating systems and
same-laptop cache reuse. No new feature, dependency upgrade or model change was
made. The services remain stopped and the original collection is preserved.
