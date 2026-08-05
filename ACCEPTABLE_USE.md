# Acceptable use

This document is not the licence. RecoverKit is licensed under Apache-2.0, which
places no restriction on the field of use. That is a deliberate choice, explained
at the bottom of this page.

What follows is what the project expects of you, why, and what the tool does to
keep you honest with yourself.

## The short version

Use RecoverKit on a device you are authorised to work on. That means one of:

- **It is yours.** You are recovering your own data.
- **You have informed consent** from the person whose data is on it, given freely,
  with a real understanding of what will be extracted.
- **You are acting under lawful authority** — a warrant, a court order, or a
  documented, lawful workplace investigation with a valid legal basis.

If none of those apply, close this page. RecoverKit will run anyway — it has no
way to know — and that is precisely why the responsibility is yours and not the
tool's.

## Owning the phone is not owning the data

This is the part people get wrong, so it gets its own section.

The [Mobile Verification Toolkit](https://docs.mvt.re/en/latest/license/) draws a
distinction worth stealing outright: the **device owner** (whoever legally owns
the hardware) is not necessarily the **data owner** (the people whose personal
data is actually on it). RecoverKit's headline use case — "recovering your own
photos" — quietly assumes these are the same person. Very often they are not:

- A company-owned phone issued to an employee.
- A shared family tablet.
- A second-hand phone whose previous owner's data is still recoverable on it.
- A partner's or family member's phone.

And there is a case where they are *never* the same person: **every message thread
you recover has someone at the other end.** They did not consent to anything. They
are not your client, your employee, or your family member. Their words, their
photographs, and their timestamps come back with the rest. Recovering a
conversation is recovering two people's data, and one of them will never know.

Take that seriously in what you extract, what you keep, and who you show it to.

Buying a second-hand phone does not give you rights to the previous owner's
recoverable data. Owning a company phone does not automatically give you a lawful
basis to read an employee's personal messages on it — in the EU, consent obtained
from an employee is generally *not* a valid basis, because the power imbalance
undermines it. Get advice before you assume otherwise.

## What RecoverKit will not do, ever

Permanently out of scope. Not a roadmap item, not a "PRs welcome" gap:

- Exploits or vulnerability weaponisation of any kind.
- Jailbreak or root development, or bundling exploit chains.
- Lockscreen, passcode, PIN, pattern, biometric or FRP bypass.
- Brute-forcing passcodes, backup passwords, or encryption keys.
- Attacking or phishing cloud account credentials. RecoverKit will import a
  Google Takeout archive you downloaded yourself; it will never ask you for a
  Google password or authenticate on your behalf.
- Covert or persistent installation on a device, or anything designed to run
  without the knowledge of the person using that device.
- Detection evasion, anti-forensics, or tamper concealment.

Some of these would make the tool more capable. All of them would make it a
different kind of tool. See [SECURITY.md](SECURITY.md).

## Stalkerware

RecoverKit recovers data from a device you have in your hands, with authorisation.
It is not, and must not become, a way to monitor a person.

If you are considering using this on a partner's or family member's device without
their knowledge: that is the behaviour pattern of intimate partner surveillance,
it is illegal in many jurisdictions, and this project wants no part of it. If you
are on the receiving end of that and looking for help, the
[Coalition Against Stalkerware](https://stopstalkerware.org/) and
[Access Now's Digital Security Helpline](https://www.accessnow.org/help/) are
better starting points than any tool.

## What the tool does about it

Honest accounting of what these controls are and are not worth:

| Control | What it does | What it is not |
|---|---|---|
| `--authorization` is mandatory | Refuses to run without a non-empty string, records it verbatim in the manifest and prints it in the report header | Not verification. Anyone can type anything. It exists so the claim is on the record, and so the claim is a deliberate act rather than a default |
| Run manifest | Records every input and output hash, every external tool version, start and end times, and the modules that ran | Not a chain of custody by itself. It is the evidence *for* one |
| Read-only by construction | Sources are opened read-only and hashed before and after; the extraction directory is never written to | Not a write blocker. For work that must hold up, use hardware write blocking as well |
| Targeted extraction | Filter by date range, contact, and artifact type so you extract what you need rather than everything | Not enforced. It is available because pulling everything by reflex is both bad practice and, under GDPR data-minimisation rules, potentially unlawful |
| No telemetry, no network | Nothing leaves your machine | Not a promise about what *you* do with the output afterwards |

RecoverKit deliberately does **not** attempt to detect device ownership or verify
consent. Such heuristics are trivially defeated and would mostly serve to let the
project claim a safety property it does not have. Saying plainly that this is
unenforced is more useful than a checkbox that pretends otherwise.

## If you process someone else's data

Not legal advice — but if this applies to you, you already need to know it:

- **You are the data controller**, not this project. RecoverKit runs entirely on
  your machine, sends nothing anywhere, and its authors never see your data.
- **Establish your lawful basis before you extract**, not after. For DFIR work
  under GDPR that is usually legitimate interests with a documented assessment,
  or the establishment and defence of legal claims — rarely consent.
- **Expect special-category data.** Recovered photos and messages will contain
  health, sexual orientation, religious and political information about third
  parties who never consented. This is unavoidable in mobile recovery. Plan for
  it rather than being surprised by it.
- **Minimise.** Extract the date range, the thread, or the artifact type you
  actually need. RecoverKit supports this as a first-class feature.
- **Set a retention limit and honour it.** Case bundles are highly sensitive.
  Keep them encrypted at rest and delete them on schedule.
- **A DPIA is likely required** for systematic processing at any scale.

## Why this is not in the licence

MVT put its consent requirement into a modified licence. It is a principled
choice and it costs them real things: the licence is not OSI-approved, it fails
the Free Software Definition's "freedom 0", and it makes packaging for Debian and
Fedora and adoption inside organisations substantially harder.

RecoverKit takes the other trade. The expectations here are stated as clearly as
MVT's, and carry most of the same deterrent weight, while the code stays under a
standard licence that anyone can package, audit and build on. A use restriction
in a licence stops the scrupulous, who were never the problem, and does not
inconvenience anyone else.

## Reporting misuse

If you find RecoverKit being distributed as, or repackaged into, a surveillance
or stalkerware product, open an issue or contact the maintainers. We cannot stop
a fork, but we can name it.
