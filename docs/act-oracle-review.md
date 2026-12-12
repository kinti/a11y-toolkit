# Assisted ACT review of 35 cases

An agent with vision reviewed the 23 cases recorded as `cantTell` in the
v5.38.0 automatic run on the W3C corpus at
`4ce3d61b6f7b04cbf2df0082a3446e97248b9124`. Chromium rendered the original
fixtures from localhost. The review used the visible page content, the
browser title and the appearance of each image. For fixtures with an
implied `body` element, the agent located the unique target in the parsed
page. The observations were sealed with `answered_by: agent`.

The original review was not blind. In the official fixtures of the images-of-text
rule the page title is the name of the case ("Passed Example 5", "Failed
Example 2"), and Chromium rendered the pages with that title, so the
agent saw the expected outcome of those 11 cases while reviewing them.
The observations describe what each page and image show, and none of
them cites that title; a reader should weigh those 11 cases accordingly.
The 12 cases of the other two rules carry content titles.

| ACT rule | Cases reviewed | Passed | Failed | Matched reference |
| --- | ---: | ---: | ---: | ---: |
| [0va7u6 · Images contain no text](https://www.w3.org/WAI/standards-guidelines/act/rules/0va7u6/) | 13 | 8 | 5 | 13 |
| [c4a8a4 · Page title is descriptive](https://www.w3.org/WAI/standards-guidelines/act/rules/c4a8a4/) | 6 | 3 | 3 | 6 |
| [qt1vmo · Image accessible name is descriptive](https://www.w3.org/WAI/standards-guidelines/act/rules/qt1vmo/) | 6 | 3 | 3 | 6 |
| [b49b2e · Heading is descriptive (proposed)](https://www.w3.org/WAI/standards-guidelines/act/rules/b49b2e/proposed/) | 10 | 6 | 4 | 10 |
| **Total** | **35** | **20** | **15** | **35** |

On 12 December 2026 the development build revalidated the 23 original
records and added two agent observations for 0va7u6. Chromium rendered the
13 applicable pages from the local mirror in random order. The screenshots
omitted the browser title and case metadata. The reviewer already knew
the previous aggregate results and the two outstanding cases were expected
to pass. The original 23 observations remain unchanged.

- The SVG image shows fireworks above a city at night, without lettering.
- The HTML object shows Times Square. Storefront signs are incidental to
  the street scene. The image conveys the scene as a whole.

The records bind the HTML hash and questions. External image bytes can
change independently. Use the original assets at the pinned revision
`1255390731136befaf5935642af5e53d778739df` when reproducing this review.

| Resource under `test-assets/` | SHA-256 |
| --- | --- |
| `shared/fireworks.jpg` | `e1835150b2ac01ed94a03b816b5635f3b179872108de38f7cdeedfe77dac060e` |
| `0va7u6/times_square.jpg` | `e6be4f7ec047e9ffd078b68741d532d6602191b4ea085498a3f5724145afcadc` |

For b49b2e the agent read the heading names and surrounding HTML after
seeing the reference labels. These ten decisions document how the review
works. They cannot serve as an independent estimate of accuracy. A short
heading can describe a dictionary section. A later weather forecast does
not make a weather heading describe opening hours immediately below it.
The two fixtures without an exposed heading were inapplicable automatically.

The assisted run matched **781 of 781 outcomes** with zero capture errors.
Of **253 expected failures**, the automatic engine detected 238. Verified
reviews supplied the other 15 failures and 20 passes. The two image
observations resolve passes only. The W3C consistency algorithm classifies
37 of 37 approved rules as complete in this assisted run. The measurement
covers 49 rules and 781 of the 1,211 cases on this revision.
[Scope and limitations](PRECISION.md#16-act-target-selection-and-structural-rules)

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
