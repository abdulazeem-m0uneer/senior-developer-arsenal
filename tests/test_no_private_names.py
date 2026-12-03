"""No tracked file names a private project: lessons and evals taken from one project reach the toolkit scrubbed."""
import hashlib
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# sha256 of each lower-case private name (project, company, provider, person), kept as hashes so this file names none
PRIVATE = {
    "8ce75db44f206e320a852e26970fbc7ce3236121281c65c8e7d54b59a4a246a0",
    "90250dea65efa6b0d9d11a8f7803ae769fca5a50eeb5e3bc0bc76ab3270f6eb3",
    "853faee4382b581be0244e709f19f63922de9925b33262e17239ee3c5f1a6884",
    "1df38cbe202365fc6f2265391ef6aad4e52c7c09ce837bd191e4081b8749e341",
}


def private_words(text, hashes=PRIVATE):
    # words split at case changes too, so a name joined to the next word (acmecorpBackend, theAcmecorpAPI) is still found
    words = re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|[0-9]+", text)
    return sorted({w for w in {x.lower() for x in words} | set(re.findall(r"[a-z0-9]+", text.lower()))
                   if hashlib.sha256(w.encode()).hexdigest() in hashes})


class NoPrivateNamesTests(unittest.TestCase):
    def test_the_matcher_finds_a_listed_name_in_any_case_inside_a_path_or_a_domain(self):
        listed = {hashlib.sha256(b"acmecorp").hexdigest()}
        for text in ("AcmeCorp backend", "repos/acmecorp-api/x.md", "mail@acmecorp.example", "ACMECORP", "acmecorpBackend",
                     "theAcmecorpAPI"):
            with self.subTest(text=text):
                self.assertEqual(private_words(text, listed), ["acmecorp"])
        self.assertEqual(private_words("acmecorporate and notacmecorp", listed), [])

    def test_four_private_names_are_listed(self):
        self.assertEqual(len(PRIVATE), 4)
        self.assertTrue(all(re.fullmatch(r"[0-9a-f]{64}", h) for h in PRIVATE))

    def test_no_tracked_file_names_a_private_project(self):
        if (ROOT / ".git").exists():
            files = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True,
                                   check=True).stdout.decode().split("\0")
        else:  # a copy of the tracked files only (the mutation check's), with no .git
            files = [str(p.relative_to(ROOT)) for p in ROOT.rglob("*") if p.is_file()]
        self.assertGreater(len(files), 100)
        hits = {}
        for name in filter(None, files):
            try:
                text = (ROOT / name).read_text(encoding="utf-8")
            except (UnicodeDecodeError, FileNotFoundError):
                continue
            found = private_words(name + "\n" + text)
            if found:
                hits[name] = len(found)
        self.assertEqual(hits, {})


if __name__ == "__main__":
    unittest.main()
