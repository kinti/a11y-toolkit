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

The assisted run covered **694 test cases with zero capture errors**. It
detected **224 of 224 expected failures** and matched **520 of 694 outcomes
exactly**. The 174 remaining differences were between `passed` and
`inapplicable`. The generator's consistency calculation reported 37
complete approved rules for this assisted run. The separate automatic
baseline reports 34 complete approved rules and 3 partial rules.
These are project measurements on the pinned fixture set. The assisted
results use visual observations by an agent. [Automatic baseline](act-report-summary.md)

Reproduce the assisted report from a checkout of the pinned corpus with
Playwright and Chromium available.

```sh
python3 scripts/act_report.py --repo /path/to/wcag-act-rules \
  --answers docs/act-oracle-review-records.json --out-dir /tmp/act-assisted
```

The sealed records include the observation, original case URL, source
hash and question identifier for each reviewed target.
[Review records](act-oracle-review-records.json)
