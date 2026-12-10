# Testing

The project uses three testing approaches:

- **Unit and isolated logic tests** check one function or module with controlled
  inputs. There are **18**.
- **Component and integration tests** check connected components. There are
  **6**.
- **Manual end-to-end testing** checks the complete user workflow. This is
  reported separately and is not part of the 24 automated tests.

The latest automated run passed all **24 tests**.

## Testing overview

| Approach | Tests | Purpose | Result |
|---|---:|---|---|
| Unit and isolated logic | 18 | Check individual logic with mocks, fake objects, temporary files and controlled inputs | 18 passed |
| Component and integration | 6 | Check Spring components, local HTTP behavior and a real temporary Milvus database | 6 passed |
| **Automated total** | **24** |  | **24 passed** |
| Manual end-to-end | Separate | Check the full application from collection to browser search | Completed; not an automated test |

The boundary is deliberate. The controller tests use MockMvc with a mocked
service, so they are component tests rather than full integration tests. The
image-service tests use a real local HTTP server and temporary files, so they
are integration tests. The Milvus test uses a real temporary database.

## Unit and isolated logic tests

These 18 tests isolate logic with mocked dependencies, fake embeddings, fake
vector stores, temporary files and controlled inputs.

### Dataset manifest — 2 tests

File: `src/test/java/com/bankmas/image_service/service/DatasetManifestTests.java`

| Test | Scenario | Expected behavior | Result |
|---|---|---|---|
| `preventsDuplicateAssociationsButAllowsMultipleClasses` | Record one image for Elephant twice and Cat once, then reload the manifest | Ignore the duplicate association, keep both classes, preserve CSV quoting and update the existing association when its hash changes without adding a row | Passed |
| `refusesToRecordMissingOrEmptyFiles` | Record a missing file and an empty file | Raise an I/O error and do not create the manifest | Passed |

### Dataset collection and validation — 6 tests

File: `scripts/test_dataset_tools.py` (`DatasetToolsTests`)

| Test | Scenario | Expected behavior | Result |
|---|---|---|---|
| `test_collect_class_reads_structured_download_result` | Mock the Java response | Parse counts and pass the configured timeout | Passed |
| `test_default_collection_plan_has_twenty_distinct_classes` | Inspect the default class list | Contain 20 case-insensitive unique classes | Passed |
| `test_resume_skips_complete_class_and_continues_after_failure` | Give one complete class and one failed request | Skip the complete class and report the failed class | Passed |
| `test_class_count_matches_case_insensitively` | Count a class with different letter case | Return the existing count | Passed |
| `test_failed_class_does_not_stop_next_class` | Fail one class and succeed on the next | Wait, continue and report both outcomes | Passed |
| `test_summary_distinguishes_associations_from_unique_images` | Put two class rows on one image path | Report two associations, one file and one multi-class image | Passed |

### Evaluation logic — 5 tests

File: `scripts/test_evaluate_search.py` (`EvaluationMetricTests`)

| Test | Scenario | Expected behavior | Result |
|---|---|---|---|
| `test_all_results_are_relevant` | All five returned paths are relevant | Precision@1/3/5 and Recall@5 equal 1.0 | Passed |
| `test_partially_relevant_results` | Two of five returned paths are relevant | Return the expected partial precision and recall | Passed |
| `test_no_results_are_relevant` | No returned path is relevant | Return zero for every metric | Passed |
| `test_fewer_results_use_fixed_k_denominator` | Return fewer results than K | Use the fixed K denominator for Precision@K | Passed |
| `test_one_path_can_be_relevant_to_multiple_classes` | Associate one path with Cat and Golden retriever | Keep the path under both class labels | Passed |

### Python HTTP client — 1 test

File: `search-service/test_image_client.py`

| Test | Scenario | Expected behavior | Result |
|---|---|---|---|
| `test_download_uses_new_endpoint_and_returns_json` | Mock `requests.post` | Call `/images/download` with query and limit, check HTTP status and return JSON | Passed |

### Incremental indexing — 4 tests

File: `search-service/test_index_images.py` (`IndexImagesTests`)

These tests use temporary image files, a fake vector store and a mocked CLIP
encoder.

| Test | Scenario | Expected behavior | Result |
|---|---|---|---|
| `test_corrupt_image_does_not_block_valid_image` | Index one valid image and one corrupt file | Report one failure and still insert the valid image | Passed |
| `test_duplicate_hash_is_skipped_and_path_stays_relative` | Give two files with identical bytes | Insert one embedding, skip the duplicate and keep a relative path | Passed |
| `test_changed_path_removes_old_embedding` | Change a file after its old record was indexed | Delete the stale record and insert the replacement | Passed |
| `test_existing_hash_is_skipped` | Present an already indexed hash | Skip it and do not call CLIP inference | Passed |

The last four tests cover the important incremental-indexing cases: corrupt
files do not block valid files, identical content does not create duplicates,
changed content replaces stale data, and unchanged content does not trigger new
inference.

## Component and integration tests

These 6 tests check connected components without starting the complete browser
workflow.

### Spring Boot initialization — 1 test

| Test | Scenario | Expected behavior | Result |
|---|---|---|---|
| `ImageServiceApplicationTests.contextLoads` | Start the Spring application context | Context loads without an error | Passed |

### REST controller — 2 tests

File: `src/test/java/com/bankmas/image_service/controller/ImageControllerTests.java`

These are MockMvc web-layer component tests. The service is mocked, so they are
not full end-to-end integration tests.

| Test | Scenario | Expected behavior | Result |
|---|---|---|---|
| `returnsStructuredJson` | Mock a download result and call `POST /images/download` | Return HTTP 200 with download counts | Passed |
| `rejectsInvalidInputWithBadRequest` | Submit a blank query | Return HTTP 400 | Passed |

### Image service — 2 tests

File: `src/test/java/com/bankmas/image_service/service/ImageServiceTests.java`

These tests use Java's local `HttpServer`, not Openverse. They exercise real HTTP
responses, image validation, temporary files and manifest writes.

| Test | Scenario | Expected behavior | Result |
|---|---|---|---|
| `downloadsValidImageAndCountsInvalidBodyIndividually` | Return one valid PNG and one invalid body, then request the class again | Save the valid file, count the invalid file as failed, write the manifest and reuse the valid file | Passed |
| `encodesSpecialCharactersAndRejectsInvalidInput` | Use special characters, a blank query and an invalid limit | Encode query parameters and reject invalid input with HTTP 400 | Passed |

### Milvus worker — 1 test

File: `search-service/test_milvus_worker.py`

| Test | Scenario | Expected behavior | Result |
|---|---|---|---|
| `test_fresh_database_incremental_insert_search_and_clean_shutdown` | Use a real temporary Milvus Lite database | Create the collection, insert and search a vector, reopen it, confirm persistence, delete the record and close cleanly | Passed |

## Manual end-to-end validation

This is a manual check, not another automated test. The fresh-project validation
used a separate checkout on the same laptop:

1. Start Java and check `/status`.
2. Start Streamlit.
3. Download real Openverse images for Elephant and Bicycle.
4. Generate real CLIP image embeddings and insert them into Milvus.
5. Search from the browser and view ranked results.
6. Repeat indexing and confirm zero unnecessary inserts.
7. Restart Streamlit and confirm that results persist.
8. Stop the services and confirm that Milvus releases its database lock.

See the [fresh-installation validation](fresh-installation-validation.md) for
versions, warnings, cache reuse and external-service limits. There is no
automated browser end-to-end test suite.

## Running the automated tests

From the repository root:

```bash
python3.11 -m venv python/.venv
source python/.venv/bin/activate
python -m pip install -r search-service/requirements.txt

./mvnw test
python -m unittest discover -s scripts -p 'test_*.py' -v
python -m unittest discover -s search-service -p 'test_*.py' -v
```

## Testing limitations

- Not every retry, rate-limit or timeout branch has a dedicated automated test.
- Worker crash recovery and delayed-response scenarios are not tested
  exhaustively.
- There is no automated browser end-to-end test suite.
- Mocked embeddings do not measure actual CLIP retrieval quality.
- JDK 21 execution, Windows and Linux remain unvalidated.
