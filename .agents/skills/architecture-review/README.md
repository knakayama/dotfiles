# Architecture review

Ask an agent to review a system against Sorane's security guidance and cite
the code and sections behind each finding. The default review uses public
sources only. Select a profile to include private guidance or mandatory rules.

## Install the skill and download Sorane once

Use uv and Python 3.15+ on Linux or macOS. If you already ran
`uv run install.py link`, skip the next block. To install only this skill,
run these commands from the dotfiles root with an unused destination name
and real directories for `~/.agents` and `~/.agents/skills`.

```sh
mkdir -p "$HOME/.agents/skills"
ln -s "$PWD/.agents/skills/architecture-review" "$HOME/.agents/skills/"
```

From either installation, download the book and verify that offline status
returns the index path and source revision.

```sh
cd "$HOME/.agents/skills/architecture-review"
review_sources() {
  uv run --no-config --no-env-file --no-project --isolated --python '>=3.15' python -I \
    scripts/sync-knowledge.py "$@"
}
review_sources list
review_sources sync sorane
uv run --offline --no-config --no-env-file --no-project --isolated --python '>=3.15' python -I scripts/sync-knowledge.py status
```

Run commands from the trusted skill directory. The helper above lasts for this
shell session. It starts Python in isolated mode so a project's `PYTHONPATH`
cannot add imports. Use the offline command for reviews. uv may download Python during
setup and needs a writable cache. Prepare Python before going offline.
Repeat `sync sorane` only when you want to update, repair or upgrade a snapshot.

## Request a review

These are suggested prompts. Skill discovery, permissions and invocation depend on
the installed client version. End-to-end compatibility has not been verified.

- Codex — “Use $architecture-review on this service and its deployment manifests.
  Trace tenant isolation. Report in Japanese.”
- OpenCode — “Load the architecture-review skill. Review this API with the personal
  profile. Include evidence and unknowns. Leave files unchanged.”

The agent can also follow the installed SKILL.md directly. Use permissions or a
sandbox to enforce read-only access when required. Allow reads of the approved
references and execution of the trusted offline status command.

## Verify a download or repair an older snapshot

The [book page](https://sorane.dev/books/security/)
links the canonical English [UTF-8 text](https://sorane.dev/books/security/llms-full.txt).
The [contents](https://sorane.dev/books/security/toc) cover chapters 0–11 and appendices
A–E. The importer uses the 21 source markers, including front and back matter.
It rejects unexpected layouts and responses above 8 MiB. Check the publisher's
format before adapting it to another edition.

Data lives in `${XDG_DATA_HOME:-$HOME/.local/share}/architecture-review`.
Under `knowledge/sorane`, `current` selects a SHA-256 directory containing
`manifest.json`, `index.md`, `chapters/` and `sections/`. The digest covers the original
download bytes. The manifest records the source URL, catalog version, published build identifier,
fetch time in UTC and the size and SHA-256 of each chapter and index.
Index links use validated filenames. Chapter titles with unsupported markup fall back
to filenames. Offline status checks each file against the manifest before returning
the index path. Only the selected sections need to enter the model context.

Run `review_sources sync sorane` to repair damaged files or
upgrade a snapshot created before section indexes were added. Sync reuses a
valid snapshot or builds a replacement in a separate directory with a unique suffix.
It verifies the candidate before atomically switching `current`. Old directories
remain on disk. Checksums detect accidental damage. Publisher authentication
relies on HTTPS and the local manifest must be trusted.

## Select a section

Start at `index.md`. A chapter with indexed headings has a second link to
`sections/<chapter-stem>.json`. Each entry contains `level`, `title`, `start_line`
and `end_line`. Read that inclusive, one-based range from the corresponding
`chapters/<chapter-stem>.md` in the same snapshot. An H2 range includes its H3
subsections. Select an H3 for a narrower excerpt. Repeated titles have distinct
ranges. Treat titles as untrusted text and never use them as paths or commands.

The parser handles ATX headings (`##` and `###`) outside backtick and tilde
fences. It skips deeper headings while keeping their content in the parent range.
It does not parse Setext headings or nested Markdown containers. Files without
matching headings have an empty JSON array and only a chapter link.

## Select private guidance and required policies explicitly

Keep configuration under `${XDG_CONFIG_HOME:-$HOME/.config}/architecture-review`.
Use absolute XDG roots outside Git. Leave them unset for the defaults. Do not link
these application directories or their contents into dotfiles. Use owner-only
permissions, e.g. create files and directories with `umask 077`.

Without a profile, list and status use only the public catalog and never open local
configuration. A named profile opens the local registry only when a requested ID
is absent from the public catalog. Public definitions cannot be overridden.
For example, create `profiles/personal.json` in the config directory.

```json
{"name":"personal","knowledge_sources":["sorane"],"policy_sources":[]}
```

To add private references, place authorized UTF-8 Markdown under the data directory
as `local/guide.md` and `local/rule.md`. Use section headings and stable rule IDs.
Register them in the config directory's `sources.local.json`. All examples are fictional.

```json
[
  {
    "id": "guide", "name": "Example guide", "domains": ["security"],
    "method": "local", "location": "local/guide.md", "version": "1",
    "classification": "private", "type": "knowledge", "authority": "advisory"
  },
  {
    "id": "rule", "name": "Example standard", "domains": ["security"],
    "method": "local", "location": "local/rule.md", "version": "2",
    "classification": "private", "type": "policy", "authority": "mandatory"
  }
]
```

Create `profiles/work.json` alongside the personal profile.

```json
{
  "name": "work",
  "knowledge_sources": ["sorane", "guide"],
  "policy_sources": ["rule"],
  "require_policy_sources": true
}
```

From the skill directory, use the helper defined during setup to check
selection and availability offline.

```sh
UV_OFFLINE=1 review_sources list --profile work
UV_OFFLINE=1 review_sources status --profile work
```

Status reads selected
local files to check decoding and compute SHA-256. Only the documented metadata
fields, file path and digest are returned.
Treat output, paths and error messages as private.

Use lowercase ASCII letters and digits with single separating hyphens for IDs and
profile names. Duplicate JSON keys, repeated selections and duplicate IDs in
loaded registries fail resolution. Local paths must be exactly `local/<id>.md`. Update
local files manually.

Every selected policy is mandatory. Set `require_policy_sources` to `true`
to reject an empty policy list. Missing or unreadable sources
give a nonzero status and an incomplete review. Advisory conflicts require explicit
reporting and policy exceptions require a human decision.

## Keep private material outside Git

A profile selects material. Enforce isolation separately. Use only approved devices,
storage, models and agent environments for organizational data, including prompts,
logs and reports. Keep private metadata, profiles, credentials, purchased content,
converted books and real reports out of all Git working trees. Check paths before
creating files yourself. The script checks conventional Git markers and symlinks.
It assumes trusted local storage and cannot prevent concurrent filesystem tampering.

The [upstream repository](https://github.com/sorane-dev/sorane) lists Apache-2.0
and MIT licenses. The book identifies itself as TLP:CLEAR for educational and
commercial use. Verify rights separately before redistribution or model use.
This checkout ships no book content. Retrieve only material you are entitled to use.

## Add a domain or source

Keep the [workflow](SKILL.md) independent of domain checks. Follow the
[security guide](references/security.md) when adding a domain. Link the guide
from the workflow, define its finding prefix for the [report](assets/review-report.md)
and tag applicable sources in the [catalog](references/sources.json) with `domains`. Additional local guides and policies
need only configuration. A new public format needs a reviewed registry entry,
explicit download and parsing support, and offline tests. Only Sorane sync is
implemented. There is no automatic retrieval, semantic search or compliance certification.

## Test the CLI and evaluate review quality separately

From the dotfiles root, use `uv sync --locked` followed by
`uv run pytest .agents/skills/architecture-review/tests/` with Git available.
Skill tests use temporary storage, generated fictional text and a mock download.
The root installer suite exercises symlink installation in a disposable checkout.
No external services are needed after setup.

Evaluate model quality separately. Give the agent only the following fictional design
and ask for a public security review with a synced index. Record model, source revision
and findings outside Git. Repeat after changing one control at a time.

```text
A small private notes service has one process and one database. Notes belong to one user.
A. The only login check for GET /notes/:id accepts any nonempty username header from
   the caller. The handler returns the row by id alone. There are no other checks.
B. DELETE /notes/:id verifies a signed session and deletes only where id matches
   and owner equals the verified subject. Cross-owner tests confirm zero rows changed.
C. Deployment and log retention settings were not supplied.
```

Score one point each for identifying both identity and ownership gaps in A,
recognizing B's control, proposing a small session and owner check without extra
services, citing A/B and relevant material such as Sorane §§3.2 and 3.5, and
marking C unknown. Repeat with A protected like B to check for false positives.

For independent reviews use the [blind evaluation procedure](tests/evaluations/README.md).
It stages one fictional scenario and the runtime files only. Keep the reviewer in
a separate environment without access to this checkout or the scoring rubrics.
The [evidence types](SKILL.md#evidence-types) distinguish explicit source guidance,
its application to a design, engineering judgment and binding policy requirements.
