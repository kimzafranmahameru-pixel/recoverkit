# RecoverKit documentation

Start here.

## If you want to recover something

Read [GLOSSARY.md](GLOSSARY.md) if terms like BFU, WAL or carving are unfamiliar.
It is short and it makes everything else readable.

Then [ACQUISITION.md](ACQUISITION.md) to find out what is realistically
recoverable from a device in the state yours is in, and
[LIMITATIONS.md](LIMITATIONS.md) to find out what is not. Reading the second one
first saves disappointment: a good deal of what people hope for is prevented by
cryptography rather than by missing features.

Then pick the playbook that matches your situation:

| Playbook | For |
|---|---|
| [playbooks/ios-backup.md](playbooks/ios-backup.md) | Any iPhone or iPad. Analysing an existing backup, or taking a fresh one |
| [playbooks/android-noroot.md](playbooks/android-noroot.md) | Android without root. The path most people need |
| [playbooks/android-root.md](playbooks/android-root.md) | Android with root already available |
| [playbooks/whatsapp.md](playbooks/whatsapp.md) | WhatsApp specifically, on either platform |
| [playbooks/image-import.md](playbooks/image-import.md) | Analysing an image or extraction acquired with another tool |

## If you are reading a report

[CONFIDENCE.md](CONFIDENCE.md) explains what each confidence tier means and how
it was assigned. It is reproduced in the appendix of every report for exactly
this reason.

[MANIFEST.md](MANIFEST.md) explains the run manifest and shows how to verify a
run independently, including one produced by somebody else, without having
RecoverKit installed.

## If you are contributing

[ARCHITECTURE.md](ARCHITECTURE.md) covers the layers, the one rule that holds
them apart, and why GPL dependencies run as separate processes.

[DATA_MODEL.md](DATA_MODEL.md) is the field reference for `RecoveredItem` and the
recovery-method vocabulary.

[UPSTREAM.md](UPSTREAM.md) covers the relationship to iLEAPP and ALEAPP and how
to write a module that runs in both projects.

[TEST_CORPUS.md](TEST_CORPUS.md) covers how this project tests a forensic tool
without ever holding data it has no business holding.

Then [../CONTRIBUTING.md](../CONTRIBUTING.md) for setup and conventions.

## Before you use this on a device that is not yours

[../ACCEPTABLE_USE.md](../ACCEPTABLE_USE.md), particularly the section on why
owning a phone is not the same as owning the data on it. Every conversation you
recover has a second person in it who consented to nothing.

## Full index

| Document | Purpose |
|---|---|
| [GLOSSARY.md](GLOSSARY.md) | Plain-language definitions of the terms used throughout |
| [ACQUISITION.md](ACQUISITION.md) | Device state mapped to what is realistically recoverable |
| [LIMITATIONS.md](LIMITATIONS.md) | What is impossible, and the physics behind each answer |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Layers, boundaries, licence boundary, module system |
| [CONFIDENCE.md](CONFIDENCE.md) | How a recovery method becomes a confidence tier. Versioned |
| [DATA_MODEL.md](DATA_MODEL.md) | `RecoveredItem` fields and `RecoveryMethod` values |
| [MANIFEST.md](MANIFEST.md) | Run manifest reference and independent verification |
| [UPSTREAM.md](UPSTREAM.md) | Relationship to iLEAPP and ALEAPP |
| [TEST_CORPUS.md](TEST_CORPUS.md) | Fixture policy and testing without real evidence |
| [playbooks/](playbooks/) | Step-by-step guides per platform and per app |
