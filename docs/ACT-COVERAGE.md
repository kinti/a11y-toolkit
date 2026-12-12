# ACT corpus coverage, 12 December 2026

At [revision 1255390](https://github.com/w3c/wcag-act-rules/tree/1255390731136befaf5935642af5e53d778739df)
the reference file contains 1,211 examples. Before b49b2e, 453 examples
across 40 rules lacked an implementation mapping. The heading procedure adds
12 cases (six passes, four failures and two inapplicable). The engine
selects targets and requests evidence. Only the two inapplicable outcomes
are decided automatically. See the [review](act-oracle-review.md).

The [keyboard procedure](PRECISION.md#19-keyboard-cycles-and-navigation-in-either-direction)
adds all 11 examples of a1b64e automatically. The remaining **430 cases
across 38 proposals** include 140 expected failures, 183 passes and
107 inapplicable examples. Counts describe
reference fixtures. An unmapped case has no comparable ACT assertion,
even when the engine already provides related WCAG checks.

| Rule type | Mapped rules | Mapped examples | Unmapped rules | Unmapped examples |
| --- | ---: | ---: | ---: | ---: |
| Approved atomic | 37 | 593 | 0 | 0 |
| Proposed atomic | 12 | 188 | 30 | 353 |
| Proposed composite | 0 | 0 | 8 | 77 |
| Total | 49 | 781 | 38 | 430 |

## What remains to be measured

- **Keyboard and timing.** The new Tab walk covers standard navigation
  examples. It does not evaluate non-standard exits (ebe86a), establish
  the composite result (80af7b) or test character shortcuts (ffbc54).
- **Language, names and purpose.** Identical names and different URLs are
  useful evidence for a reviewer. They cannot establish whether the two
  resources serve equivalent purposes. A language code that parses
  successfully can still disagree with the actual text.
- **Media and motion.** The presence of a track or transcript link cannot
  establish whether it conveys the information in the recording. Testing
  playback and motion also requires observing the page over time.
- **Composite rules.** A procedure must combine its input rules using
  the stated logic. Counting a related atomic result again would overstate
  independent coverage. The 42 proposed atomic rules exclude composites.

The table below lists every outstanding rule, ordered by expected failure
count within each type. Each identifier links to the W3C proposal.

## Atomic proposals

| ID | Rule | Failed | Passed | Inapplicable | Total |
| --- | --- | ---: | ---: | ---: | ---: |
| [fd3a94](https://www.w3.org/WAI/standards-guidelines/act/rules/fd3a94/proposed/) | Links with identical accessible names and same context serve equivalent purpose | 8 | 9 | 7 | 24 |
| [2eb176](https://www.w3.org/WAI/standards-guidelines/act/rules/2eb176/proposed/) | Audio element content has transcript | 6 | 3 | 2 | 11 |
| [5effbb](https://www.w3.org/WAI/standards-guidelines/act/rules/5effbb/proposed/) | Link in context is descriptive | 6 | 9 | 3 | 18 |
| [b20e66](https://www.w3.org/WAI/standards-guidelines/act/rules/b20e66/proposed/) | Links with identical accessible names have equivalent purpose | 6 | 12 | 3 | 21 |
| [cc0f0a](https://www.w3.org/WAI/standards-guidelines/act/rules/cc0f0a/proposed/) | Form field label is descriptive | 6 | 7 | 3 | 16 |
| [36b590](https://www.w3.org/WAI/standards-guidelines/act/rules/36b590/proposed/) | Error message describes invalid form field value | 5 | 3 | 1 | 9 |
| [4c31df](https://www.w3.org/WAI/standards-guidelines/act/rules/4c31df/proposed/) | Audio or video element that plays automatically has a control mechanism | 5 | 3 | 3 | 11 |
| [aizyf1](https://www.w3.org/WAI/standards-guidelines/act/rules/aizyf1/proposed/) | Link is descriptive | 5 | 4 | 3 | 12 |
| [e88epe](https://www.w3.org/WAI/standards-guidelines/act/rules/e88epe/proposed/) | Image not in the accessibility tree is decorative | 5 | 5 | 10 | 20 |
| [ucwvc8](https://www.w3.org/WAI/standards-guidelines/act/rules/ucwvc8/proposed/) | HTML page language subtag matches default language | 5 | 4 | 6 | 15 |
| [047fe0](https://www.w3.org/WAI/standards-guidelines/act/rules/047fe0/proposed/) | Document has heading for non-repeated content | 4 | 9 | 1 | 14 |
| [1a02b0](https://www.w3.org/WAI/standards-guidelines/act/rules/1a02b0/proposed/) | Audio and visuals of video element have transcript | 4 | 4 | 1 | 9 |
| [4b1c6c](https://www.w3.org/WAI/standards-guidelines/act/rules/4b1c6c/proposed/) | Iframe elements with identical accessible names have equivalent purpose | 4 | 10 | 9 | 23 |
| [9bd38c](https://www.w3.org/WAI/standards-guidelines/act/rules/9bd38c/proposed/) | Content has alternative for visual reference | 4 | 15 | 2 | 21 |
| [ab4d13](https://www.w3.org/WAI/standards-guidelines/act/rules/ab4d13/proposed/) | Video element content is media alternative for text | 4 | 1 | 2 | 7 |
| [afb423](https://www.w3.org/WAI/standards-guidelines/act/rules/afb423/proposed/) | Audio element content is media alternative for text | 4 | 1 | 2 | 7 |
| [f51b46](https://www.w3.org/WAI/standards-guidelines/act/rules/f51b46/proposed/) | Video element auditory content has captions | 4 | 2 | 2 | 8 |
| [fd26cf](https://www.w3.org/WAI/standards-guidelines/act/rules/fd26cf/proposed/) | Video element visual-only content is media alternative for text | 4 | 1 | 2 | 7 |
| [off6ek](https://www.w3.org/WAI/standards-guidelines/act/rules/off6ek/proposed/) | HTML element language subtag matches language | 4 | 5 | 5 | 14 |
| [1ea59c](https://www.w3.org/WAI/standards-guidelines/act/rules/1ea59c/proposed/) | Video element visual content has audio description | 3 | 2 | 2 | 7 |
| [b40fd1](https://www.w3.org/WAI/standards-guidelines/act/rules/b40fd1/proposed/) | Document has a landmark with non-repeated content | 3 | 4 | 1 | 8 |
| [ebe86a](https://www.w3.org/WAI/standards-guidelines/act/rules/ebe86a/proposed/) | Focusable element has no keyboard trap via non-standard navigation | 3 | 3 | 1 | 7 |
| [ee13b5](https://www.w3.org/WAI/standards-guidelines/act/rules/ee13b5/proposed/) | Video element visual-only content has transcript | 3 | 3 | 2 | 8 |
| [ye5d6e](https://www.w3.org/WAI/standards-guidelines/act/rules/ye5d6e/proposed/) | Document has an instrument to move focus to non-repeated content | 3 | 8 | 1 | 12 |
| [aaa1bf](https://www.w3.org/WAI/standards-guidelines/act/rules/aaa1bf/proposed/) | Audio or video element that plays automatically has no audio that lasts more than 3 seconds | 2 | 2 | 3 | 7 |
| [d7ba54](https://www.w3.org/WAI/standards-guidelines/act/rules/d7ba54/proposed/) | Video element visual-only content has audio track alternative | 2 | 1 | 2 | 5 |
| [ffbc54](https://www.w3.org/WAI/standards-guidelines/act/rules/ffbc54/proposed/) | No keyboard shortcut uses only printable characters | 2 | 6 | 2 | 10 |
| [7677a9](https://www.w3.org/WAI/standards-guidelines/act/rules/7677a9/proposed/) | Device motion based changes to the content can also be created from the user interface | 1 | 4 | 1 | 6 |
| [c249d5](https://www.w3.org/WAI/standards-guidelines/act/rules/c249d5/proposed/) | Device motion based changes to the content can be disabled | 1 | 3 | 1 | 5 |
| [efbfc7](https://www.w3.org/WAI/standards-guidelines/act/rules/efbfc7/proposed/) | Text content that changes automatically can be paused, stopped or hidden | 1 | 5 | 5 | 11 |

## Composite proposals

| ID | Rule | Failed | Passed | Inapplicable | Total |
| --- | --- | ---: | ---: | ---: | ---: |
| [80af7b](https://www.w3.org/WAI/standards-guidelines/act/rules/80af7b/proposed/) | Focusable element has no keyboard trap | 5 | 7 | 4 | 16 |
| [c3232f](https://www.w3.org/WAI/standards-guidelines/act/rules/c3232f/proposed/) | Video element visual-only content has accessible alternative | 4 | 3 | 2 | 9 |
| [c5a4ea](https://www.w3.org/WAI/standards-guidelines/act/rules/c5a4ea/proposed/) | Video element visual content has accessible alternative | 4 | 3 | 2 | 9 |
| [1ec09b](https://www.w3.org/WAI/standards-guidelines/act/rules/1ec09b/proposed/) | Video element visual content has strict accessible alternative | 3 | 2 | 2 | 7 |
| [80f0bf](https://www.w3.org/WAI/standards-guidelines/act/rules/80f0bf/proposed/) | Audio or video element avoids automatically playing audio | 2 | 3 | 3 | 8 |
| [e7aa44](https://www.w3.org/WAI/standards-guidelines/act/rules/e7aa44/proposed/) | Audio element content has text alternative | 2 | 3 | 3 | 8 |
| [eac66b](https://www.w3.org/WAI/standards-guidelines/act/rules/eac66b/proposed/) | Video element auditory content has accessible alternative | 2 | 2 | 2 | 6 |
| [cf77f2](https://www.w3.org/WAI/standards-guidelines/act/rules/cf77f2/proposed/) | Bypass Blocks of Repeated Content | 1 | 12 | 1 | 14 |

## Reproduce the inventory

From the project root, using the pinned local mirror and Python 3.9 or newer, run the following Python code.

```python
from collections import Counter, defaultdict
from scripts import act_report
import json
from pathlib import Path
root = Path('/tmp/act-rules')
_, meta = act_report._tablas_w3c(str(root))
corpus = root / 'content-assets/wcag-act-rules/testcases.json'
groups = defaultdict(Counter)
for case in json.loads(corpus.read_text())['testcases']:
    rid = case['ruleId']
    if rid not in act_report.REGLA_SEÑALES:
        groups[rid][case['expected']] += 1
for rid in sorted(groups):
    print(rid, meta[rid]['frontmatter']['rule_type'], dict(groups[rid]))
```
