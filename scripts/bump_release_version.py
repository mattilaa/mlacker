#!/usr/bin/env python3
"""Prepare a minor release or advance the patch version after a tag release."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

from ci_version import source_version, NUMBER

VERSION_FILES = ("version.txt", "mlang.toml")


def run(*args, cwd):
    return subprocess.check_output(args, cwd=cwd, text=True).strip()


def clean_version_files(root):
    if run("git", "status", "--porcelain", "--", *VERSION_FILES, cwd=root):
        raise ValueError("version files have local changes; commit or stash them first")


def write_version(root, version):
    manifest_file = root / "mlang.toml"
    manifest = manifest_file.read_text()
    # Change only package metadata; leave dependency/plugin versions intact.
    manifest = re.sub(r'(?ms)(^\[package\]\s*\n.*?^version\s*=\s*")[^"]+("\s*$)',
                      lambda match: match[1] + version + match[2], manifest, count=1)
    manifest_file.write_text(manifest)
    (root / "version.txt").write_text(version + "\n")
    print(f"Updated source version to {version}. Review and commit the diff.")


def prepare_minor(root, tag):
    if not re.fullmatch(rf"v{NUMBER}\.{NUMBER}\.0", tag):
        raise ValueError("the minor release tag must use vMAJOR.MINOR.0 (no leading zeros)")
    if run("git", "branch", "--show-current", cwd=root) != f"release/{tag}":
        raise ValueError(f"prepare this version on branch release/{tag}")
    clean_version_files(root)
    current = source_version(root)
    version = tag[1:]
    if current == version:
        print(f"Version is already {version}.")
        return False
    major, minor, _ = map(int, current.split("."))
    if version != f"{major}.{minor + 1}.0":
        raise ValueError(f"{tag} is not the next minor version after {current}")
    write_version(root, version)
    return True


def bump(root, tag, assume_yes=False):
    match = re.fullmatch(rf"v({NUMBER})\.({NUMBER})\.({NUMBER})(?:\.{NUMBER})?", tag)
    if not match:
        raise ValueError("release tag must use vMAJOR.MINOR.PATCH[.BUILD] (no leading zeros)")
    released = tuple(map(int, match.groups()))
    next_version = (*released[:2], released[2] + 1)
    next_text = ".".join(map(str, next_version))

    # Resolve an actual local tag, and reject bumping an unrelated checkout.
    run("git", "rev-parse", "--verify", f"refs/tags/{tag}^{{commit}}", cwd=root)
    run("git", "merge-base", "--is-ancestor", f"refs/tags/{tag}", "HEAD", cwd=root)
    release = json.loads(run("gh", "release", "view", tag, "--json",
                             "tagName,isDraft,isPrerelease,publishedAt", cwd=root))
    if (release["tagName"] != tag or release["isDraft"] or
            release["isPrerelease"] or not release["publishedAt"]):
        raise ValueError("the tag must have a published, non-prerelease GitHub Release")
    clean_version_files(root)

    current_text = source_version(root)
    current = tuple(map(int, current_text.split(".")))
    if current > released:
        print(f"Version is already {current_text}; no bump needed after {tag}.")
        return False
    if current != released:
        raise ValueError(f"source version {current_text} does not match released {tag}")

    print(f"Published release: {tag}\nProposed source version: {current_text} -> {next_text}")
    print("Files: " + ", ".join(VERSION_FILES))
    if not assume_yes:
        try:
            confirmed = input("Apply this patch version bump? [y/N] ").strip().lower() in ("y", "yes")
        except EOFError:
            confirmed = False
        if not confirmed:
            print("Cancelled; no files changed.")
            return False

    write_version(root, next_text)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    operation = parser.add_mutually_exclusive_group(required=True)
    operation.add_argument("--release-tag", help="published release, e.g. v0.3.1")
    operation.add_argument("--prepare-minor", metavar="TAG",
                           help="prepare the next minor version on release/TAG")
    parser.add_argument("--yes", action="store_true",
                        help="skip local prompt; automation must obtain confirmation by PR review")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    try:
        if args.prepare_minor:
            prepare_minor(root, args.prepare_minor)
        else:
            bump(root, args.release_tag, args.yes)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
