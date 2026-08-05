# Security policy

## Reporting a vulnerability

Report privately through
[GitHub Security Advisories](https://github.com/recoverkit/recoverkit/security/advisories/new).
Please do not open a public issue for a security problem.

Include what you did, what happened, what you expected, and the output of
`recoverkit doctor`. Expect an acknowledgement within 7 days and an assessment
within 30. Credit is given in the advisory unless you prefer otherwise.

## What counts as a vulnerability here

RecoverKit reads hostile input by definition: databases, filesystem images and
device output that may be corrupt, truncated, or deliberately malformed. The
things we care about most:

- **Path traversal on extraction.** A backup or archive entry whose path escapes
  the case bundle. This is the highest-severity class in this codebase — an
  attacker-supplied backup should never be able to write outside `extraction/`.
- **Writes to the source.** Anything that mutates the evidence being analysed
  breaks the tool's core promise. Treat any such bug as critical.
- **Silently wrong output.** A recovered item attributed to the wrong
  conversation, the wrong timestamp, or a confidence tier it did not earn. A
  wrong message body is worse than no message body, because someone may rely on
  it. This is a security issue in this project even though it is not a memory
  safety issue.
- **Leakage of recovered content** into logs, temporary files outside the case
  bundle, crash output, or anywhere on the network.
- **Command injection** through filenames, device identifiers, or any value that
  reaches an external tool invocation.
- Denial of service through malformed input, where the failure is not a clean,
  reported parse error.

## What is not a vulnerability

- **RecoverKit recovers data.** That is the purpose. Reports of the form "this
  tool can read deleted messages" describe the feature.
- **Vulnerabilities in Android or iOS**, or in third-party tools RecoverKit
  invokes. Report those to their maintainers. We will help you find the right
  contact.
- **`--authorization` can be bypassed by typing anything.** Documented and
  intentional; see [ACCEPTABLE_USE.md](ACCEPTABLE_USE.md). It is an audit-trail
  entry, not an access control, and the docs say so.

## Contributions we decline

Regardless of quality, and regardless of how the contribution is framed:

- Exploits, exploit chains, or vulnerability weaponisation.
- Jailbreak or root development, or bundled exploit binaries.
- Lockscreen, passcode, PIN, pattern, biometric or FRP bypass.
- Brute-force or key-recovery attacks against passcodes, backup passwords or
  encryption keys.
- Cloud credential attacks, phishing flows, or anything that authenticates to a
  third-party account on the user's behalf.
- Covert, persistent, or hidden-from-the-user operation.
- Detection evasion or anti-forensic capability.

This boundary is what keeps RecoverKit installable, packageable and defensible.
It is not under discussion. If your work needs one of these, it needs a different
project.

Accepting an image, dump or backup produced by *other* tools is fine and
supported — RecoverKit analyses what you bring it. Building the acquisition
method that requires an exploit is what we will not do.

## Handling evidence in bug reports

Never attach a real case bundle, backup, database or extraction to an issue.
They contain the personal data of the device owner and of everyone they ever
messaged.

Reproduce with a synthetic fixture instead — `tests/corpus/generators/` builds
databases and trash trees with known contents specifically for this. If a bug
only reproduces on real data, say so and we will work out a redacted reproduction
privately.
