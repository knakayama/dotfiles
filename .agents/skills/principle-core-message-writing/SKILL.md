---
name: principle-core-message-writing
description: Use when writing or revising any text a human may read — normal replies, progress reports, explanations, review comments, PR descriptions, commit messages, docs, UI copy, code comments — regardless of medium or length. Uses the target reader and the intended after-effect as the axis to make the core message stand out and cut what doesn't help.
user-invocable: true
---

# Core Message Writing

A guide focused entirely on **what to decide first** so the core message stands out.

AI leans toward adding information, which produces wordy text with a blurry core. This skill prevents that.

## Out of scope

- **Tone and style.** Formal or casual, first person or not: decide that separately for the medium. This skill covers only the medium-independent part: making the core stand out.
- Quoted or copied source text and machine-readable syntax are not prose; don't rewrite them. When revising prose, keep any required format and required information.

## Core stance

**The best text is the minimum text that makes the core message clearly stand out.** The goal is not to be short. The goal is to make the core stand out; being minimal is the result. Don't reverse that order.

To do this, decide the target reader × after-effect, and judge everything against it. AI tends to add information and blur the core, so always review after writing.

---

## 1. Decide before writing (the heart of this skill)

Before writing, put these two into words. If they are unclear, the core will blur.

- **Target reader:** Who will read this? What can they reasonably know when they encounter it? Use terms they recognize. When an unfamiliar term is necessary, introduce it by its purpose and give its exact name. Name the specific resource when known.
- **After-effect / desired action:** After reading, how should the reader feel? What should they do?

Infer the reader and after-effect from the request and conversation context. You don't need to explain or confirm them with the user each time. For short replies, just decide what must be conveyed, write it, then check that the core comes through and cut what doesn't help.

For longer text, also decide these to keep the axis steady:

- **Sub-messages:** the points that support the core (2–3 at most)
- **What not to say:** things you deliberately leave out (out of scope)

Before shortening, identify the information the reader needs to understand, decide, or act. Keep the main answer and any decision, next action, expected result, exact value, or condition the reader needs. Cut repetition and background that do not change their understanding or next step.

## 2. After writing, adjust toward making the core stand out

One test: **does this make the core stand out, or blur it?** This is not a fixed rule like "remove repetition" or "skip background." The same element stays (or even gets added) if it sharpens the core, and goes if it blurs it.

- **Repetition:** Repetition that sharpens the core is fine and can be effective. Other repetition (returning to side topics, saying the same thing in other words) blurs the core → cut it.
  - Don't restate the same claim two or three times in a row in different words. Don't spell out steps the reader can infer (state a non-obvious cause-and-effect once).
  - Don't re-explain the same claim in full in another section. To remind the reader, e.g. in a closing, use one short line, not a re-explanation.
- **Background knowledge:** Include and even emphasize background that matters to the core. Cut background that doesn't.
- **Generic openers and throat-clearing** ("In recent years...", "In today's fast-moving world, X is more important than ever"): these almost always blur the core → cut them and start with the point.
- **Roundabout phrasing and step-by-step narration of what's obvious from the text:** cut if it doesn't serve the core.
- **Low-information parenthetical rewording:** Cut parenthetical glosses by default. Keep one only when **both** are true: (a) the target reader doesn't know the term, and (b) the term connects to the core.
  - Bad: expanding or glossing terms the reader already knows. "EM (engineering manager)", "deploy (push to production)", "profile (where credentials are stored)".
  - If the reader knows the direct term, use it from the start; don't stack a gloss on it (if "exponential backoff" is understood, just write that).
  - OK (exception): the reader is outside the field and the gloss connects to the core, e.g. "NVC (Nonviolent Communication)". Defining an unfamiliar acronym on first use, when it recurs in the text, is also OK.
  - Not covered: adding concrete values in parentheses is not this pattern. It is an addition that sharpens the core ("runtime dropped (20 min → 8 min)").

On the "sharpen" side, never cut these as "obvious":

- **Explanations tied directly to the core** (e.g. what each part means). Cutting them makes the reader stumble.
- **Transitions** ("First...", "Next..."). Saying what comes next lowers cognitive load.

### Headings

- Use headings only when needed. Write short or single-topic pieces flat.
- Make headings specific enough that the name alone tells you what's inside.
  - Bad: "Our approach to X", "About X", "How X works"
  - Good: "Commit messages are too verbose", "Use a sub-agent to isolate from conversation context"
- **Reading only the headings from top to bottom should tell the whole story.**
- Vary depth: detail on what matters, brief on what doesn't. Don't give every section equal weight.

---

## Final checklist

After writing, ask:

- [ ] Does the core stand out from the opening, pointed at the chosen after-effect?
- [ ] Did I avoid opening with a generic platitude?
- [ ] Is any core-blurring repetition or side-topic background left? (Repetition that sharpens is OK.)
- [ ] Can the reader find the main answer and the details needed to act or verify the result?
- [ ] Can the reader identify each important term, shorthand, and resource from the text?
- [ ] Do the headings alone tell the story?
