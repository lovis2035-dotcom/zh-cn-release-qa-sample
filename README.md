# Simplified Chinese release QA for a subscription flow

Three issues caught on a 375 px mobile screen, a three-string patch, and one repeatable retest. The dummy product and its seeded defects are fictional.

| Before | After |
| --- | --- |
| **Trial.** The renewal sentence drops the US$12 variable. The button says “Pay now” but opens a review screen. | **Trial.** The renewal sentence includes US$12. The button now says “Review subscription details.” |
| ![Before: no amount in the renewal sentence; the button reads Pay now](runs/before/01-trial.png) | ![After: US$12 appears in the renewal sentence; the button reads Review subscription details](runs/after/01-trial.png) |
| **Active trial.** The cancellation label needs 180 px and only 92 px is available. | **Active trial.** The shorter “Cancel renewal” label fits, and the same click changes the subscription state. |
| ![Before: the cancelled renewal label is truncated, highlighted with a red box](runs/before/03-active-annotated.png) | ![After: the full Cancel renewal label fits inside the button](runs/after/03-active.png) |

## Scope

One trial flow on Chromium at 375 × 600. The script checks the English and Chinese locale files, runs trial → review → active → cancelled, and asserts the simulated state after each click. The browser runs locally and blocks network requests. The included reports came from Chromium 145.0.7632.6.

| Finding | How to reproduce | Proposed change |
| --- | --- | --- |
| The renewal sentence drops the amount | Open the trial screen. The pricing card shows US$12, but the renewal sentence omits it. The Chinese message also drops the `{total}` placeholder. | Restore `{total}` in `trial_notice` and use wording that says when the monthly price applies. |
| The first button implies immediate payment | On the trial screen, click `立即付款`. The click opens review and leaves the subscription state unchanged. | Change `preview_cta` to `核对订阅信息` (“Review subscription details”). |
| The cancellation label is truncated | Continue from review to the active screen. At 375 px, the label needs 180 px and has 92 px available. | Change `cancel_cta` to the concise `取消续费` (“Cancel renewal”), then verify that the full label fits and clicking it changes the simulated state. |

The dropped amount is flagged in both the locale file and the rendered UI, so the [before report](runs/before/report.json) shows four flags for three defects. The [after report](runs/after/report.json) shows zero flags after the [three-key patch](zh-CN.patch.json). The highlighted image above is a copy of the [unmarked screenshot](runs/before/03-active.png).

## Reproduce the two runs

From the repository root, run the following commands with Python 3. The `--output` option writes a fresh copy of the evidence outside the included runs.

```text
python -m pip install playwright
python -m playwright install chromium
python qa.py before --output rerun
python qa.py after --output rerun
```

The first command that runs the sample exits with code `1` because it detects the seeded defects. The second exits with code `0`. On a machine with Microsoft Edge or Chrome already installed, you can skip the browser download and add `--channel msedge` or `--channel chrome` to both runs. Use a system with a Simplified Chinese font to reproduce the rendering.

`fixture.html` holds the UI, `messages.json` holds the original strings, and `zh-CN.patch.json` holds the three proposed corrections. The script applies the patch in memory during the `after` run.
