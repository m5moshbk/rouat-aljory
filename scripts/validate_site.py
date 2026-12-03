#!/usr/bin/env python3
"""Static checks for the M5mOsH portfolio. Uses only Python's standard library."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
HTML_FILE = ROOT / "index.html"
html = HTML_FILE.read_text(encoding="utf-8")

class SiteAudit(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = []
        self.anchor_targets = []
        self.external_blank_without_rel = []
        self.service_cards = 0
        self.project_cards = 0
        self.repo_cards = 0
        self.tags = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if attrs.get("id"):
            self.ids.append(attrs["id"])
        href = attrs.get("href", "")
        if href.startswith("#"):
            self.anchor_targets.append(href[1:])
        if tag == "a" and href.startswith(("https://", "http://")):
            if attrs.get("target") == "_blank" and "noopener" not in attrs.get("rel", "").split():
                self.external_blank_without_rel.append(href)
        if "data-service" in attrs:
            self.service_cards += 1
        if "data-project" in attrs:
            self.project_cards += 1
        if "repo-card" in attrs.get("class", "").split():
            self.repo_cards += 1

audit = SiteAudit()
audit.feed(html)
errors = []

duplicates = [key for key, count in Counter(audit.ids).items() if count > 1]
missing = sorted(set(audit.anchor_targets) - set(audit.ids))
if duplicates:
    errors.append(f"Duplicate HTML IDs: {duplicates}")
if missing:
    errors.append(f"Broken internal anchors: {missing}")
if audit.service_cards < 9:
    errors.append(f"Expected at least 9 clickable service cards; found {audit.service_cards}")
if audit.project_cards < 6:
    errors.append(f"Expected at least 6 actionable project cards; found {audit.project_cards}")
if audit.repo_cards < 4:
    errors.append(f"Expected at least 4 curated public repository cards; found {audit.repo_cards}")
if audit.external_blank_without_rel:
    errors.append(f"External target=_blank links missing noopener: {audit.external_blank_without_rel}")
required = {
    "Arabic RTL document": '<html lang="ar" dir="rtl">' in html,
    "mobile navigation handler": "toggle.addEventListener('click'" in html,
    "service card handler": "document.querySelectorAll('[data-service]')" in html,
    "project card handler": "document.querySelectorAll('[data-project]')" in html,
    "copy request handler": "copyButton.addEventListener('click',copyRequestBrief)" in html,
    "public GitHub API integration": "https://api.github.com/users/" in html,
    "safe repository text rendering": "description.textContent=repo.description" in html,
    "GitHub API fallback": "تعذر الاتصال بواجهة GitHub العامة" in html,
    "reduced-motion support": "prefers-reduced-motion: reduce" in html,
    "copyright footer": "© M5mOsH All Rights Reserved" in html,
}
for label, passed in required.items():
    if not passed:
        errors.append(f"Missing required feature: {label}")

if errors:
    print("SITE VALIDATION: FAILED")
    for error in errors:
        print(f"- {error}")
    sys.exit(1)

print("SITE VALIDATION: PASSED")
print(f"- {len(audit.ids)} unique IDs; no broken internal anchors")
print(f"- {audit.service_cards} actionable service cards")
print(f"- {audit.project_cards} actionable project cards")
print(f"- {audit.repo_cards} curated GitHub repository cards")
print("- Navigation, copy action, public GitHub integration, fallback, RTL and reduced-motion checks passed")
