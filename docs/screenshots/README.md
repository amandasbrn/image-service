# Screenshot capture guide

All six PNGs exist and appear in the main README. They were reviewed locally
during the final audit. These rules also apply to replacement captures. Review
public sharing and source attribution before submission; see the [submission
checklist](../submission-checklist.md).

| Filename | Capture |
|---|---|
| `01-search-overview.png` | Main Streamlit page with the search form and sidebar visible. |
| `02-natural-language-search.png` | A descriptive query with Top-K set to five, ranked images and similarity scores. |
| `03-download-and-index.png` | A completed sidebar download/index action with real counts. |
| `04-mixed-category-search.png` | A query whose real results span more than one collection class. |
| `05-error-handling.png` | A real handled warning or error, such as an empty query warning. |
| `06-semantic-limitation.png` | Optional real example where semantic retrieval is imperfect. |

## Capture rules

1. Use the real application. Do not generate or mock screenshots.
2. Keep the browser size and zoom consistent.
3. Crop only unused desktop space. Do not change results, ranks or scores.
4. Remove usernames, absolute paths, notifications, tokens and unrelated tabs.
5. Use only images shown by the assessment application. Check the assignment's
   image-use and licence rules before sharing them.
6. Check each screenshot against the final application before linking it in README.

After a file exists, add its matching README image link. Example:

```markdown
![Semantic image search overview](docs/screenshots/01-search-overview.png)
```

Add a demonstration video only after reviewing its privacy and image-use rules.
