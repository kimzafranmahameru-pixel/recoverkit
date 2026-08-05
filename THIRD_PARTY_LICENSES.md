# Third-party software

RecoverKit is licensed under Apache-2.0. It uses third-party software under its
own licence terms, listed here in the style Autopsy uses for its embedded
software section. Regenerate the tables with `python tools/licenses.py`; CI
checks this file for drift.

**Integration mode is a licence-relevant fact, not a technical detail.** Read the
next section before adding anything.

## The licence boundary

RecoverKit integrates third-party software in exactly two ways:

- **import** — the code runs inside the RecoverKit process. Only permissive and
  weak-copyleft licences (MIT, BSD, Apache-2.0, LGPL) are acceptable here.
- **subprocess** — the program runs as a separate process, exchanging data
  through the command line, files and pipes. RecoverKit builds arguments, launches
  it, and parses its output. Nothing is linked or imported.

Everything under the **GNU GPL is subprocess-only, without exception.** Two
independent reasons:

1. Importing a GPL library into a distributed work makes the combined work
   subject to the GPL, which Apache-2.0 cannot satisfy. Running a separate
   program at arm's length does not, per the FSF's own position on programs that
   communicate through pipes and command-line arguments.
2. The Sleuth Kit's core is licensed under the IBM Public License and the Common
   Public License, both of which are **incompatible with the GPL**. A project that
   went GPL and also linked TSK in-process would have an unresolvable conflict.
   This is why Autopsy is Apache-2.0, and RecoverKit follows the same reasoning.

GPL programs are also **never bundled** and never appear in `dependencies`.
`recoverkit doctor` detects them and prints the install command for your system.
The Docker image ships them as separately-licensed components under the GPL's
mere-aggregation terms, with each component's source and licence available.

## Runtime dependencies (imported)

| Component | Licence | Purpose |
|---|---|---|
| [typer](https://github.com/fastapi/typer) | MIT | Command-line interface |
| [rich](https://github.com/Textualize/rich) | MIT | Terminal tables and progress output |
| [pydantic](https://github.com/pydantic/pydantic) | MIT | Data model validation at module boundaries |
| [Jinja2](https://github.com/pallets/jinja) | BSD-3-Clause | HTML report templating |

## Optional dependencies (imported, installed via extras)

| Component | Extra | Licence | Purpose |
|---|---|---|---|
| [adbutils](https://github.com/openatx/adbutils) | `android` | MIT | Android device enumeration and orchestration |
| [sqlite-dissect](https://github.com/dod-cyber-crime-center/sqlite-dissect) | `carve` | DC3 permissive (MIT text) | SQLite freelist, WAL and unallocated-space carving |
| [pytsk3](https://github.com/py4n6/pytsk) | `carve` | Apache-2.0 | Python bindings to The Sleuth Kit; orphan inode recovery |
| [libewf-python](https://github.com/libyal/libewf) | `ewf` | LGPL-3.0-or-later | EnCase E01 evidence container access |
| [pywebview](https://github.com/r0x0r/pywebview) | `gui` | BSD-3-Clause | Desktop window using the OS-native webview |

Planned for later releases, listed here so the licensing position is visible up
front: [ccl_segb](https://github.com/cclgroupltd/ccl_segb) (MIT, iOS SEGB streams),
[blackboxprotobuf](https://github.com/nccgroup/blackboxprotobuf) (MIT, protobuf
without schemas), [ccl_leveldb](https://github.com/cclgroupltd/ccl_chromium_reader)
(MIT).

## External programs (subprocess, not bundled)

Detected by `recoverkit doctor`. Version and SHA-256 of each one actually used
are recorded in every run manifest.

| Program | Licence | Integration | Purpose |
|---|---|---|---|
| [pymobiledevice3](https://github.com/doronz88/pymobiledevice3) | **GPL-3.0** | subprocess | iOS backup and AFC access, including the iOS 17+ userspace tunnel |
| [pyiosbackup](https://github.com/matan1008/pyiosbackup) | **GPL-3.0** | subprocess | iOS backup keybag and per-file decryption |
| [wa-crypt-tools](https://github.com/ElDavoo/wa-crypt-tools) | **GPL-3.0** | subprocess | WhatsApp crypt12/14/15 decryption |
| [PhotoRec / TestDisk](https://github.com/cgsecurity/testdisk) | **GPL-2.0-or-later** | subprocess | Filesystem carving, fragmented JPEG and MP4/MOV recovery |
| [The Sleuth Kit](https://github.com/sleuthkit/sleuthkit) CLI | IPL / CPL / GPL / MIT / BSD (per file) | subprocess | Filesystem metadata walking (`fls`, `icat`, `mmls`) |
| [Android platform-tools (`adb`)](https://developer.android.com/tools/releases/platform-tools) | Apache-2.0 | subprocess | Android device communication |
| [WhatsApp-Chat-Exporter](https://github.com/KnugiHK/WhatsApp-Chat-Exporter) | MIT | subprocess | WhatsApp message database parsing |
| [iLEAPP](https://github.com/abrignoni/iLEAPP) / [ALEAPP](https://github.com/abrignoni/ALEAPP) | MIT | subprocess | Live-artifact parsing; output ingested into the ledger |
| [FQLite](https://github.com/pawlaszczyk/fqlite) | Apache-2.0 | optional subprocess | Independent second opinion on SQLite carving results |
| [bulk_extractor](https://github.com/simsong/bulk_extractor) | Public domain / mixed | optional subprocess | Text feature extraction from unallocated space |
| [whatsapp-backup-downloader-decryptor](https://github.com/giacomoferretti/whatsapp-backup-downloader-decryptor) | Apache-2.0 | optional subprocess | WhatsApp Google Drive backup handling |

## Conventions adopted

| Source | Licence | What we adopted |
|---|---|---|
| [iLEAPP / ALEAPP](https://github.com/abrignoni/iLEAPP) | MIT | The `__artifacts_v2__` module declaration and `@artifact_processor` convention, adopted verbatim so modules are portable in both directions. Any parser copied from these projects keeps its original attribution header. See [docs/UPSTREAM.md](docs/UPSTREAM.md) |
| [MVT](https://github.com/mvt-project/mvt) | MVT License 1.1 | The *shape* of the run manifest (`info.json`) as a design reference, and the device-owner vs data-owner distinction in [ACCEPTABLE_USE.md](ACCEPTABLE_USE.md). **No MVT code is used**, because its licence is not OSI-approved and is incompatible with our distribution goals |
| [Autopsy](https://github.com/sleuthkit/autopsy) | Apache-2.0 | The structure of this document, and the licensing strategy described above |

## Deliberately not used

Listed so nobody rediscovers these the hard way. All three are good tools; the
problem is purely legal.

| Component | Why not |
|---|---|
| [whapa](https://github.com/B16f00t/whapa) | No licence file. Under copyright law that means all rights reserved, regardless of the repository being public. Excellent WhatsApp toolset — usable as reading, never as a dependency |
| [iOSbackup](https://github.com/avibrazil/iOSbackup) | No declared licence on GitHub and an empty PyPI licence field |
| [iphone_backup_decrypt](https://github.com/jsharkey13/iphone_backup_decrypt) | Licence not resolvable at the repository root (NOASSERTION). Widely used, but the licence must be settled before it can be a dependency |
| [MVT](https://github.com/mvt-project/mvt) code | MVT License 1.1 restricts field of use, is not OSI-approved, and would block Debian and Fedora packaging. We reference its design, not its source |
| [mdegrazia/SQLite-Deleted-Records-Parser](https://github.com/mdegrazia/SQLite-Deleted-Records-Parser), [walitean](https://github.com/n0fate/walitean), [bring2lite](https://github.com/bring2lite/bring2lite) | No licence files, and all unmaintained. Valuable as published methodology; `sqlite-dissect` covers the same ground under a licence we can use |

## Attribution requirements we honour

- **Apache-2.0 components** — `NOTICE` retained and shipped.
- **MIT and BSD components** — copyright notice and permission text retained in
  any file we adopt, with the original header intact.
- **LGPL components** — used as separately-installable packages, satisfying the
  relinking requirement. Not statically bundled.
- **GPL components** — separate programs, not derivative works. In the Docker
  image, distributed under mere aggregation with source availability per
  Debian practice.
