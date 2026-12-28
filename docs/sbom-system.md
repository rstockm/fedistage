# Inventory: system components and assets

Supplements [`sbom.cdx.json`](sbom.cdx.json) (Python packages from the development environment, generated with `make sbom`). As of 24 December 2026, development machine Fedora 44 (aarch64). For the deployed instance, all Debian and Python packages with version are in [`sbom-image.txt`](sbom-image.txt) (base `python:3.13-slim`, by digest in the `Dockerfile`; additionally `uv` 0.8.22 for the build). The license texts of the Debian packages are in the image under `/usr/share/doc/*/copyright`; an evaluation per package is pending. Instead of bubblewrap the instance uses libseccomp2 (LGPL-2.1). The table below describes the development machine.

## Runtime

Python packages at runtime: Django (BSD-3-Clause), asgiref (BSD-3-Clause), sqlparse (BSD), Gunicorn (MIT), Pillow (MIT-CMU), WhiteNoise (MIT). The remaining SBOM entries are development and checking tools.

| System component | Version | License per package (abridged) |
|---|---|---|
| Python | 3.14.11 | Python-2.0.1 |
| SQLite | 3.51.2 | public domain (blessing) |
| LibreOffice Impress | 26.2.7.3 | MPL-2.0, LGPL-3.0 and others |
| Poppler tools | 26.01.0 | GPL-2.0 or GPL-3.0 and others |
| bubblewrap | 0.12.0 | LGPL-2.1-or-later |
| util-linux (`prlimit`) | 2.41.6 | GPL-2.0 and others |
| gettext (build only) | 0.26 | GPL-3.0-or-later and others |
| Liberation fonts | 2.1.5 | OFL-1.1-RFN |
| Carlito | 1.103 | OFL-1.1 |
| Chromium (browser test only) | 159.0 | BSD-3-Clause and others |

The programs are called as separate processes and are not shipped along.

## Bundled assets

- `static/` (CSS, JavaScript, favicon, grain texture): created in the project, no third-party code.
- `static/fonts/`: Inter Tight (latin, latin-ext, variable, woff2), Copyright The Inter Project Authors, OFL-1.1; license text in [`OFL.txt`](../static/fonts/OFL.txt) is shipped along. Taken from Fediwings.
- `demo/`: invented talk, generated with `demo/make_demo.py`. The PDFs embed Carlito and Liberation Serif (OFL-1.1, embedding permitted).
- `40C3/`: pitch material with its own bill of materials, currently not part of the repository.

## Open

- Own code: AGPL-3.0-or-later ([LICENSE](../LICENSE)). The runtime packages (BSD, MIT, MIT-CMU) and the OFL fonts are compatible with it.
- The page footer links the source code. Whoever operates a modified version must offer their own there under AGPL §13 (`SOURCE_URL`).
- If a container image is built and redistributed, the source and notice obligations of the GPL/LGPL components must be fulfilled.
