# AI-ready docs

From DS-930 v1.0 section 1.7.3 and checklist D. Use this when an agent file points to design docs, ADRs, or other docs the AI will read.

| Principle | Meaning | Example |
| --- | --- | --- |
| Structured | Headings, tables, and types a machine can parse | Markdown headings for design docs, type definitions for data |
| Explicit context | Write the what, why, and when in the doc itself, plus what it is *not* | 1–2 line purpose at the top of each file. ADRs that record the background of decisions |
| Traceable | You can follow requirement → design → code → test | Ticket and ADR IDs cross-referenced |
| Machine-readable | Clear names and labels, no vague words | `UserId`, `ISODateString`, `describe` labels in tests |

Remove stale or superseded content. Outdated context can push the model toward wrong answers.

Checklist:

- [ ] Types use meaningful names
- [ ] Public APIs document return values and side effects
- [ ] Error types and their meanings are listed
- [ ] Test files have `describe` labels that say what they test
- [ ] Important architecture decisions are recorded as ADRs
- [ ] Agent files and prompt definitions are committed to the repo
