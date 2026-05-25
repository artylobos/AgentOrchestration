# Release Archives

Release archives are built with deterministic metadata and normalized text file
line endings before checksums are generated. This prevents archive digests from
changing when the same generated text is produced on runners with different
platform defaults.

The normalized policy is declared in `.gitattributes` for release inputs such as
Python, Markdown, YAML, TOML, and config files. The packaging script also
normalizes CRLF and bare CR bytes to LF before adding those text files to the
archive.

Build the archive and checksum locally:

```bash
python scripts/build_release_archive.py --output-dir dist/release
```

The output directory contains the release tarball and `SHA256SUMS`. CI builds
the same archive on Ubuntu and Windows runners, then compares the generated
checksum files. A checksum drift between runner platforms fails the workflow.
