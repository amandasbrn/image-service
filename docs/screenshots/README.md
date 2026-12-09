# Screenshot capture guide

All six PNGs now exist and are displayed in the main README. They were visually
reviewed locally during the final audit. The rules below also apply to any
replacement captures. Public sharing and source-image attribution still require
the author's review; see [submission checklist](../submission-checklist.md).

| Filename | Capture |
|---|---|
| `01-search-overview.png` | Main Streamlit page with the search form and sidebar visible. |
| `02-natural-language-search.png` | A descriptive query with Top-K set to five, ranked images and similarity scores. |
| `03-download-and-index.png` | A completed sidebar download/index action with real counts. |
| `04-mixed-category-search.png` | A query whose real results span more than one collection class. |
| `05-error-handling.png` | A real handled warning or error, such as an empty query warning. |
| `06-semantic-limitation.png` | Optional real example where semantic retrieval is imperfect. |

## Capture rules

1. Use the real running application. Do not generate or mock screenshots.
2. Keep the browser window and zoom level consistent across captures.
3. Crop only unused desktop area; do not alter results, ranks or scores.
4. Remove usernames, local absolute paths, notifications, tokens and unrelated
   browser tabs from the frame.
5. Use only images displayed by the assessment application and confirm that the
   intended submission method is consistent with the assignment and source
   image licence requirements.
6. Check every screenshot against the final application before enabling its
   README image link.

After a file exists, uncomment or add its matching block in the README, for
example:

```markdown
![Semantic image search overview](docs/screenshots/01-search-overview.png)
```

An optional demonstration video can be linked near the screenshot section after
the real recording has been reviewed for the same privacy and image-use rules.
