# Assisted ACT review of 23 cases

An agent with vision reviewed the 23 cases recorded as `cantTell` in the
v5.38.0 automatic run on the W3C corpus at
`4ce3d61b6f7b04cbf2df0082a3446e97248b9124`. Chromium rendered the original
fixtures from localhost. The review used the visible page content, the
browser title and the appearance of each image. For fixtures with an
implied `body` element, the agent located the unique target in the parsed
page. The observations were sealed with `answered_by: agent`.

The review was not blind. In the official fixtures of the images-of-text
rule the page title is the name of the case ("Passed Example 5", "Failed
Example 2"), and Chromium rendered the pages with that title, so the
agent saw the expected outcome of those 11 cases while reviewing them.
The observations describe what each page and image show, and none of
them cites that title; a reader should weigh those 11 cases accordingly.
The 12 cases of the other two rules carry content titles.

| ACT rule | Cases reviewed | Passed | Failed | Matched reference |
| --- | ---: | ---: | ---: | ---: |
| [0va7u6 · Images contain no text](https://www.w3.org/WAI/standards-guidelines/act/rules/0va7u6/) | 11 | 6 | 5 | 11 |
| [c4a8a4 · Page title is descriptive](https://www.w3.org/WAI/standards-guidelines/act/rules/c4a8a4/) | 6 | 3 | 3 | 6 |
| [qt1vmo · Image accessible name is descriptive](https://www.w3.org/WAI/standards-guidelines/act/rules/qt1vmo/) | 6 | 3 | 3 | 6 |
| **Total** | **23** | **12** | **11** | **23** |

The 2026-12-12 development build verified the same 23 records against
the current questions and HTML at `1255390731136befaf5935642af5e53d778739df`.
It detected **246 of 246 expected failures** with zero capture errors
and matched **756 of 758 outcomes** exactly. The W3C consistency algorithm
classifies 37 of 37 approved rules as complete in this assisted run.
Two questions remain unanswered. The engine now requests review of a
raster resource inside SVG `image` and an HTML `object` with image data.
The existing records do not cover those two fixtures. Both are `cantTell`
in both runs. No new answers were supplied.

The earlier run on 9 December matched 520 of 694 outcomes exactly. The
current assisted run matches 692 of those same 694 cases and all 64
additional cases. [Scope and limitations](PRECISION.md#16-act-target-selection-and-structural-rules)

Chromium detected the missing visible-focus indicator (`oj04fd`) using
the fixture's original CSS. WebKit detected the two scroll regions that
rely on browser-provided focus (`0ssw9k`). The same browser profile without
oracle answers completed 34 of 37 approved rules. [Automatic report](act-report-summary.md)
· [Scroll-region browser comparison](PRECISION.md#9-scroll-region-focus-across-browsers)

To reproduce the assisted report, check out the pinned corpus with its
`test-assets` directory and install Playwright's Chromium and WebKit.

```sh
python3 scripts/act_report.py --repo /path/to/wcag-act-rules --lang en --development --scroll-browser webkit \
  --answers docs/act-oracle-review-records.json --out-dir /tmp/act-assisted
```

The sealed records include the observation, original case URL, source
hash and question identifier for each reviewed target.
[Review records](act-oracle-review-records.json)
