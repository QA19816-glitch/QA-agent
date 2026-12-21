"""Create a Playwright projects JSON array from an explicit browser and locale matrix."""

import argparse
import json
import re


def projects(locales):
    for locale in locales:
        if not re.fullmatch(r"[a-z]{2,3}(-[A-Z]{2})?", locale):
            raise ValueError("use language or language-REGION")
    return [
        dict(
            name=f"{browser}-{locale}-{width}",
            use=dict(
                browserName=browser,
                locale=locale,
                viewport=dict(width=width, height=844),
            ),
        )
        for browser in ["chromium", "firefox", "webkit"]
        for locale in dict.fromkeys(locales)
        for width in [390, 1280]
    ]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("locales", nargs="+")
    print(json.dumps(projects(p.parse_args().locales), indent=2))
