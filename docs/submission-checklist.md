# Submission readiness audit

Audited 9 December 2026 (Australia/Sydney) against local HEAD
`10600088fe98e36710fe5f0827043e1fe4cbffc3`, plus the pending documentation,
screenshots and Part B/C evidence. **Verdict: ready with documented limitations.**
The application works. The author still must review publication files, commit
and push approved files, and check the rendered GitHub page. This audit did not
commit, push, submit or change permissions.

Submission URL: **https://github.com/amandasbrn/image-service**.
The Git remote is verified. Repository visibility and collaborator access were
not verifiable because the local `gh` client uses an unavailable enterprise
GitHub host. Before submission, check whether the repository is public. If it is
private, grant access to **@Pararawendy** and **@davidsirait**. This audit did not
inspect or change permissions.

## Requirement-to-evidence checklist

“Verified” means supported by source, saved artifacts or an executed check. It
does not mean every failure case was tested.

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
| Architecture/design explanations | Partially verified | README has the three-component diagram; `docs/architecture.md` keeps the detailed flow; final GitHub rendering remains manual |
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

Current counts came from `dataset_summary.py --include-indexed` with Streamlit
stopped, followed by a read-only index check. All 105 paths and hashes are
unique. There are zero duplicate embeddings, duplicate associations, missing
files, hash mismatches or untracked images. All 100 historical references still
exist with their original hashes and matching index records.

The five additions have the collection label `city lights`. Screenshot 03 shows
five new downloads and 100 existing indexed images. This matches the explanation
that the expansion happened during demonstration preparation.
The Part C Elephant/Bicycle sample is in a separate temporary checkout. It was
not added to the original dataset. This audit did not collect, index, evaluate,
delete or reset original data.

## Historical results preserved

All six tracked benchmark CSVs are byte-for-byte identical to HEAD:
`class_metrics.csv`, `class_ranked_results.csv`, `dataset_validation.csv`,
`natural_language_results.csv`, `query_timings.csv`, `performance_summary.csv`.
The manual judgments and Penguin diagnostics were also preserved.

Recomputed summaries from existing CSV rows agree with README:

- Original 100-image class benchmark: P@1 100%, P@3 96.7%, P@5/R@5 91%,
  14/20 perfect P@5 classes and nine mismatches.
- Supplied manual review: 28/30 relevant, mean P@3 93.3%, nine perfect queries.
  Only aggregate judgements are stored; no rank-level labels were invented.
- Saved pipeline timing: startup 1.678s/0.482s, mean encoding 6.371ms,
  retrieval 1.393ms, warm mean 7.764ms and median 7.353ms. These exclude browser
  rendering and downloads and cover the original 100-image run.

The later Penguin diagnostics used the expanded local collection. They are
exploratory, not replacements for the original benchmark. Fresh Openverse
collection may return different images and scores. README writes future results
to `evaluation-results/new-run/` to protect the historical CSVs. Parts C and D
did not rerun the evaluation.

## Latest validation

Part D ran these commands with the Python environment activated:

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
timestamp fallback warning. Invalid test images produced expected failure
messages. Tests used temporary files, databases, mocked responses and synthetic
vectors. The audit only read the original index.

Part C tested **JDK 27.0.1.1**, **Python 3.11.15**, macOS 26.6.2 arm64, a new
virtual environment and four real downloads. JDK 21 is declared in `pom.xml`
but was unavailable and remains unvalidated. Maven, pip, Hugging Face caches and
global runtimes were reused. Windows, Linux and a completely clean machine were
not tested.

The Ctrl+C worker `KeyboardInterrupt` in Part C did not leave a lock. The
database reopened and searches persisted. The final worker test and read-only
audit also closed successfully. No cleanup or correctness failure appeared, so
the application was not changed.

## Repository hygiene and documentation review

- Inspected tracked paths and all 88 unique file blobs in local Git refs with
  token, private-key, secret-assignment and absolute-path patterns. No matching
  credentials or private keys were found. This scoped scan cannot rule out every secret.
- No downloaded collections, database files, virtual environments or truststores
  were found in the inspected paths. `.gitignore` excludes `downloads/`, `*.db`,
  `*.db.*`, `.venv/`, `.env*`, `.local/`, caches and Maven output. Keep private
  configuration in those ignored locations; certificate filenames elsewhere are not blanket-ignored.
- `image-service.code-workspace` uses a relative path. Evaluation CSVs use
  relative image filenames and contain no personal filesystem paths in the scan.
- `python/clip_experiment.ipynb`,
  `src/main/java/com/bankmas/image_service/controller/test.ipynb` and
  `image-service.code-workspace` were removed from Git tracking but kept locally.
  The notebooks contain personal paths, embedded images and old experiments.
  Older commits still contain them because history was not rewritten. Review or
  sanitize them before publication.
- The guarded `scripts/maintenance/` utilities remain separate from normal use.
  The duplicate experiment points to `scripts/downloads`, so it is not a
  supported command. Do not run reset/delete utilities for validation.
- All six screenshots were inspected locally. No credentials, emails or personal
  absolute paths were visible. Browser sidebars, a profile icon and a desktop
  pet overlay remain visible; tighter recaptures could improve presentation. No
  screenshot pixels changed in this audit.
- The manifest includes BY, BY-SA, BY-NC, BY-NC-SA, BY-ND, BY-NC-ND and PDM
  labels. Screenshots and notebook outputs reproduce some of these images but do
  not show per-image attribution. Check the assignment's image-use and sharing
  rules before publication. Openverse availability alone does not settle this.
  This audit provides no legal clearance.
- No `.mov` recording is present in the current workspace or Git history. The
  `*.mov` ignore rule remains, so future local recordings stay untracked. Review
  any copy elsewhere before publishing. No broken video link remains.
- README screenshot placeholders were removed. All six image references and
  local document/CSV links resolve. The repository URL matches the Git remote.
  Visibility remains a manual check because the GitHub API host was unavailable.
  Commands and endpoints match the source and Part C.
- README uses a fenced `flowchart TB` with the three required components.
  `docs/architecture.md` keeps the four detailed pipelines. Static review found
  no syntax issue. No Mermaid CLI was available, and GitHub did not render the
  diagrams here. Final GitHub diagram and screenshot checks remain manual.

## Cleanup applied

These files were removed from Git tracking but remain local:

- `image-service.code-workspace` — IDE workspace configuration;
- `python/clip_experiment.ipynb` — historical CLIP experiment with local paths
  and embedded outputs; and
- `src/main/java/com/bankmas/image_service/controller/test.ipynb` — legacy
  controller notebook.

No files were moved. The local `.mov` demonstration recording remains in
`docs/screenshots/` and is ignored by `*.mov`. Generated downloads, Milvus
databases, Python caches, build output, `.DS_Store` files and virtual environments
remain local and ignored. Git history was not rewritten, so removed files remain
visible in earlier commits.

The tracked tree keeps Java under `src/`, Python search code under
`search-service/`, collection/evaluation tools under `scripts/`, historical
results under `evaluation-results/`, and Part B/C/D documents under `docs/`.
No restructuring was needed.

At the end of this cleanup, `git status --short` shows:

```text
 M .gitignore
 M README.md
 M docs/submission-checklist.md
D  image-service.code-workspace
D  python/clip_experiment.ipynb
D  src/main/java/com/bankmas/image_service/controller/test.ipynb
```

No application, dataset, database or benchmark CSV changed.

## Author actions before submission

1. Review screenshot/notebook image use, attribution, personal notebook paths
   and optional video inclusion. Keep the original dataset and database local.
2. Review and commit the final README, audit documents, six approved PNGs and
   two Part B CSVs. The three local notebook/workspace files stay untracked.
   Include the Part B and Part C reports. Restore the optional video only if you
   decide to publish it.
3. Push the reviewed commit. Check the README Mermaid diagram, image layout and
   links on GitHub. This local audit cannot check an unpublished page.
4. Submit the repository URL. If it is private, grant the named assessors access.

Recommended final commit message:
`docs: finalize assessment evidence, reproducibility checks and submission audit`

No functional blocker was found. Remaining limits are the publication review,
final rendered-page check, untested JDK 21/other operating systems and same-laptop
cache reuse. No feature, dependency, or model changed. Services remain stopped
and the original collection is preserved.
