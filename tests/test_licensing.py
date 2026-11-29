"""The repository's Open Game License copy keeps the license text that osrlib ships."""

import re
from importlib.resources import files
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
LICENSE_OGL = REPO_ROOT / "LICENSE-OGL.md"
BODY_END = "END OF LICENSE"


def _body(text: str) -> str:
    """Cut a license file down to the license text that every copy shares.

    The cut starts at the line that holds the heading alone. The preamble above it may
    quote the heading in a sentence, as the copy on osrlib's main branch does, and that
    mention is not the start.

    Args:
        text: A whole Open Game License file.

    Returns:
        The text from the `DESIGNATION OF PRODUCT IDENTITY` heading line through
        `END OF LICENSE`.
    """
    heading = re.search(r"^DESIGNATION OF PRODUCT IDENTITY$", text, re.MULTILINE)
    assert heading is not None, "the file has no DESIGNATION OF PRODUCT IDENTITY heading line"
    return text[heading.start() : text.index(BODY_END, heading.start()) + len(BODY_END)]


def test_the_body_starts_at_the_heading_line_not_at_a_mention() -> None:
    preamble = 'Everything from "DESIGNATION OF PRODUCT IDENTITY" on reproduces the page.\n\n'
    license_text = "DESIGNATION OF PRODUCT IDENTITY\n\nThe names.\n\nEND OF LICENSE"
    assert _body(preamble + license_text + "\n") == license_text


def test_the_repository_license_body_matches_the_installed_osrlib_copy() -> None:
    # The header above the body is osr-forge's own section 8 designation. From Necrotic
    # Gnome's designations through END OF LICENSE, the text is osrlib's, unchanged.
    repository = LICENSE_OGL.read_text(encoding="utf-8")
    installed = (files("osrlib.data") / "LICENSE-OGL.md").read_text(encoding="utf-8")
    assert _body(repository) == _body(installed)
    assert repository.rstrip().endswith(BODY_END)
