# Run manifest

Every run writes a `manifest.json` to the case bundle. It records what was run,
against what, with which tools, under what stated authorisation, and what came
out. Its shape follows the `info.json` written by MVT, because that design has
been used in real casework and there is no reason to invent a different one.

The manifest is what lets someone else check the work, including someone who does
not have RecoverKit installed.

## Example

```json
{
  "tool": "recoverkit",
  "version": "0.1.0",
  "schema_version": 1,
  "confidence_mapping_version": 1,

  "run_id": "01JZ8K3M4N5P6Q7R8S9T0V1W2X",
  "case_id": "my-phone",
  "examiner": "David",
  "authorization": "owner-self",

  "target": {
    "platform": "ios",
    "model": "iPhone14,2",
    "os_version": "18.5",
    "serial_sha256": "9f2c...",
    "state": "AFU",
    "timezone": "Europe/Madrid"
  },

  "started_utc": "2026-08-05T09:12:44Z",
  "ended_utc": "2026-08-05T09:31:07Z",

  "modules": [
    {"name": "ios.photos_trashed", "version": "1.0"},
    {"name": "ios.photos_syndication", "version": "1.0"}
  ],

  "external_tools": [
    {"name": "pymobiledevice3", "version": "10.3.1",
     "path": "/usr/bin/pymobiledevice3", "sha256": "3a7f..."}
  ],

  "inputs": [
    {"path": "extraction/Manifest.db", "sha256": "c41d...",
     "size": 1048576, "post_sha256": "c41d..."}
  ],

  "outputs": [
    {"path": "recovered/intact_trash/9f/9f2c...jpg",
     "sha256": "9f2c...", "size": 2847362}
  ],

  "counts_by_method": {"intact_trash": 37, "gap_inferred": 1412},

  "device_state_pre": {"free_bytes": 12884901888, "battery": 84},
  "device_state_post": {"free_bytes": 12884901888, "battery": 81},

  "errors": []
}
```

## Fields

### Provenance of the run

`tool`, `version` and `schema_version` identify what produced the file.
`confidence_mapping_version` is separate and matters more than it looks: it says
which version of [CONFIDENCE.md](CONFIDENCE.md) the tiers in this run were
computed under. Without it, a report read years later cannot be interpreted
correctly.

`run_id` is a sortable unique identifier. `case_id` and `examiner` are yours to
set.

`authorization` is the string you supplied on the command line, recorded verbatim.
RecoverKit refuses to run without a non-empty value. It is an audit-trail entry,
not an access control, and [ACCEPTABLE_USE.md](../ACCEPTABLE_USE.md) says so
plainly rather than implying the tool has verified anything.

### Target

Identifies the device or image. `serial_sha256` is a hash rather than the serial
number itself, so a manifest can be shared for verification without disclosing a
device identifier. `state` records BFU or AFU, which determines what was reachable
at all. `timezone` is what device-local display times are reconstructed from,
since everything is stored in UTC.

### Tools

`modules` lists the artifact modules that ran, with versions. `external_tools`
lists every external binary actually invoked, with its version, resolved path and
SHA-256.

Recording the hash of the binary matters because "PhotoRec 7.2" is not a
sufficient description of what ran. A distribution patch changes behaviour without
changing the version string, and reproducing a run six months later means using
the same binary, not a similarly-numbered one.

### Inputs and outputs

Every input file carries `sha256` taken before analysis and `post_sha256` taken
after. For static images and files these must be equal, and RecoverKit fails
loudly if they are not, which is how the read-only guarantee is demonstrated
rather than merely asserted.

Every output file in `recovered/` appears in `outputs` with its hash and size. The
test suite asserts this both ways: nothing in `recovered/` is absent from the
manifest, and nothing in the manifest is missing from disk.

### Device state

For live acquisition only, and the honest part of the document.

Hashing before and after proves nothing was written **when the source is a static
file or image**. A live device does not work that way: it mutates continuously
while you are talking to it, whatever you do. Hashing a live device twice would
produce two different answers for reasons that have nothing to do with RecoverKit.

So for live acquisition, RecoverKit records a state snapshot before and after
instead: free space, battery, app versions, database modification times. Then it
states plainly, here and in the report, that **live acquisition is not
bit-repeatable**. Presenting a pre/post hash pair for a live device would look more
rigorous and mean less, which is the kind of trade this project declines.

### Errors

Every module failure, skipped artifact and unparsed record, with a reason. An
empty result and a failed module are different outcomes and the manifest
distinguishes them. A report that shows no WhatsApp messages because the module
crashed must not look like a report that shows no WhatsApp messages because there
were none.

## Verifying a run independently

No RecoverKit installation required. Every hash is standard SHA-256 over file
bytes.

```sh
cd cases/my-phone

# Every declared output exists and matches its recorded hash.
python3 - <<'EOF'
import hashlib, json, pathlib
m = json.loads(pathlib.Path("manifest.json").read_text())
bad = 0
for entry in m["inputs"] + m["outputs"]:
    p = pathlib.Path(entry["path"])
    if not p.exists():
        print("MISSING", p); bad += 1; continue
    actual = hashlib.sha256(p.read_bytes()).hexdigest()
    if actual != entry["sha256"]:
        print("MISMATCH", p); bad += 1
print("OK" if not bad else f"{bad} problem(s)")
EOF

# The sources were not modified during analysis.
python3 -c "
import json,pathlib
m=json.loads(pathlib.Path('manifest.json').read_text())
for i in m['inputs']:
    if i.get('post_sha256') and i['post_sha256']!=i['sha256']:
        print('SOURCE MODIFIED:', i['path'])
"
```

RecoverKit also ships this as `recoverkit verify <case-dir>`, which additionally
checks that every ledger row's `content_sha256` resolves to a stored file and that
`source_artifact` paths all exist. The manual version above is included because
the point of an open format is that you do not need our tool to check our work.

## What the manifest is not

It is not a chain of custody. It is one input to one. A chain of custody covers
physical handling, who had the device when, and under what authority — none of
which software can attest to.

It is not proof that a hardware write blocker was used. RecoverKit opens sources
read-only and demonstrates non-modification by hashing, which is a strong claim
about this tool's behaviour and no claim at all about the rest of the setup. For
work that must hold up, use write blocking as well. Autopsy documents the same
division of responsibility for the same reason.
