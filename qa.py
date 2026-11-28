"""Run release checks against the fictional Northstar Notes checkout."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parent
PLACEHOLDER = re.compile(r"\{[A-Za-z_][\w.-]*\}")
PAYMENT_WORDING = re.compile(r"立即付款|立即支付|确认付款")


def read_json(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def check_resources(source, localized):
    findings = []
    for key, value in source.items():
        if key not in localized:
            findings.append({"id": "MISSING_KEY", "key": key})
            continue
        expected = Counter(PLACEHOLDER.findall(value))
        actual = Counter(PLACEHOLDER.findall(localized[key]))
        if actual != expected:
            findings.append({
                "id": "PLACEHOLDER", "key": key, "expected": dict(expected), "actual": dict(actual)
            })
    return findings


def check_checkout(browser, html, localized, output):
    page = browser.new_page(viewport={"width": 375, "height": 600}, locale="zh-CN")
    page.route("**/*", lambda route: route.abort())
    findings = []
    try:
        def capture(name):
            page.screenshot(path=output / f"{name}.png", full_page=True, animations="disabled")
            return f"{name}.png"

        page.set_content(html)
        page.evaluate("messages => window.configureDemo(messages)", localized)
        page.evaluate("document.fonts.ready")
        screen = page.locator("#screen")
        advance = page.locator("#advance")
        expect(screen).to_have_attribute("data-stage", "trial")
        expect(screen).to_have_attribute("data-subscription", "none")
        trial = capture("01-trial")
        trial_text = page.locator("#description").inner_text()
        if "US$12" not in trial_text:
            findings.append({"id": "RENEWAL_COPY", "key": "trial_notice", "screenshot": trial})

        label = advance.inner_text()
        advance.click()
        expect(screen).to_have_attribute("data-stage", "review")
        expect(screen).to_have_attribute("data-subscription", "none")
        review = capture("02-review")
        if PAYMENT_WORDING.search(label):
            findings.append({
                "id": "CTA_ACTION_MISMATCH", "key": "preview_cta", "label": label,
                "result": "Opens review; leaves subscription state unchanged.", "screenshots": [trial, review]
            })

        advance.click()
        expect(screen).to_have_attribute("data-stage", "active")
        expect(screen).to_have_attribute("data-subscription", "active")
        cancel_label = page.locator("#cancel-label")
        width = cancel_label.evaluate("element => ({visible: element.clientWidth, content: element.scrollWidth})")
        active = capture("03-active")
        if width["content"] > width["visible"]:
            findings.append({"id": "LABEL_CLIPPED", "key": "cancel_cta", "widths_px": width, "screenshot": active})

        page.locator("#cancel").click()
        expect(screen).to_have_attribute("data-stage", "cancelled")
        expect(screen).to_have_attribute("data-subscription", "cancelled")
        return findings
    finally:
        page.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=("before", "after"))
    parser.add_argument("--channel", choices=("msedge", "chrome"), help="Use a locally installed browser.")
    parser.add_argument("--output", type=Path, default=ROOT / "runs")
    args = parser.parse_args()
    output = args.output.resolve() / args.case
    output.mkdir(parents=True, exist_ok=True)

    messages = read_json("messages.json")
    localized = dict(messages["zh-CN"])
    if args.case == "after":
        localized.update(read_json("zh-CN.patch.json"))
    findings = check_resources(messages["en"], localized)
    with sync_playwright() as playwright:
        options = {"channel": args.channel} if args.channel else {}
        browser = playwright.chromium.launch(**options)
        try:
            findings.extend(check_checkout(browser, (ROOT / "fixture.html").read_text(encoding="utf-8"), localized, output))
            result = {
                "fixture": "Fictional product, no live payments",
                "case": args.case,
                "browser": browser.version,
                "viewport": "375 x 600",
                "flow": "trial > review > active > cancelled",
                "findings": findings
            }
        finally:
            browser.close()
    (output / "report.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{args.case}: {len(findings)} checks flagged; {output / 'report.json'}")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
