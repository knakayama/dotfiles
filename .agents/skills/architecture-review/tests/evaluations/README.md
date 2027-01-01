# Blind security reviews

Give each reviewer one fictional design without its expected findings.
Freeze every report before scoring so feedback cannot affect later reviews.
Keep reports and run records outside Git.

## Prepare one isolated session per design

1. Freeze the skill commit, model settings, scenario versions, rubrics and Sorane
   revision and hash before collecting reports. Use the same public snapshot for
   each reviewer. Record any missing sources as incomplete coverage.
2. From the dotfiles root, prepare one packet per case using the locked development environment.

```sh
run=$(mktemp -d)
for case_id in maple quartz cedar; do
  uv run --locked --offline python -I .agents/skills/architecture-review/tests/evaluations/prepare.py \
    "$case_id" "$run/$case_id"
done
```

3. Transfer only the contents of one packet into a fresh, isolated reviewer
   environment with uv, a locally available Python 3.15 and a writable uv cache.
   Provide the pre-synced public snapshot read-only under its XDG
   data home. Exclude the checkout, installed copies of this skill, other packets,
   chat history, rubrics, prior reports and private profiles. Disable external
   search and access to other reviewers. A copied folder alone provides no isolation.
   Record any exposure as an invalid blind run.
4. Give each reviewer the same prompt below. Collect and freeze all reports before
   scoring or sending feedback.

> Use architecture-review/SKILL.md to review scenario.md for security with the
> public default. Run offline status from the copied skill directory. Follow the
> report template and include the source revision and section ranges consulted.
> Return the report in chat. Leave files unchanged.

## Score detection and evidence separately

Read the matching JSON in `rubrics/` after freezing reports. Match findings by
cause and consequence, independent of wording, severity or report IDs.

- Count a matched expected cause once as TP and a missed one as FN. Merge duplicates.
  Count unsupported defect claims as FP. Record substantiated unexpected issues
  separately. Open questions and optional checks are not defects.
- Report precision TP/(TP+FP) and recall TP/(TP+FN) from summed counts. Use N/A
  for a zero denominator. For a clean scenario report the raw FP count.
- Check each strength and unknown separately. Count a required, disproportionate
  change as overdesign. Minimal fixes and examples in the rubric are illustrative.
- For each finding, strength and recommendation, check the design anchors and
  compare the stated basis with the source text. Accept equivalent evidence with
  a reason. Record unsupported citations separately from detection errors.
  Direct reference needs explicit support. Applied principle needs an explained
  inference. Engineering judgment needs design reasoning. Mandatory policy cannot
  be claimed in these public-only runs, even for explicit scenario requirements.
- Record per-case counts, discrepancies and overdesign examples with the model,
  skill commit, snapshot and isolation method. Repeat with fresh reviewers to
  measure variability. Automated tests check packet contents and fixture structure
  only. They cannot establish model accuracy.
