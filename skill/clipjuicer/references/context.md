# Context and labels

The context tells you, and the CLI, what the recordings are and which labels exist.
Pass it the same way to every command (`--context …` plus `--preset …` when it is not YAML).

## Quick: description + preset

```bash
--context "Five customer interviews about onboarding to our analytics product" --preset interview
```

`--context` also accepts a `.md`/`.txt` file with longer notes (still needs `--preset`).

| Preset | Labels (bold = not rendered) |
|--------|------------------------------|
| `interview` | intro, question, answer, story, insight, reaction, **off_topic** |
| `podcast` | intro, topic, story, insight, **sponsor**, **off_topic** |
| `conference` | intro, keynote, demo, qa, **off_topic** |
| `tutorial` | intro, concept, demo, tip, summary, **off_topic** |
| `sales-call` | intro, discovery, demo, objection, close, **off_topic** |
| `event` | arrival, speech, performance, reaction, **off_topic** |

## Custom: YAML

Use YAML when the user has their own themes, such as research-synthesis codes ("pain
point", "workaround", "feature request"), or when speaker roles matter.
Generate a starter file with `clipjuicer init-context --preset interview -o context.yaml` and edit it:

```yaml
project_name: "Onboarding research — Nov 2024"
description: "Customer interviews about the first week with the product."
video_type: "user interview"
audience: "product team"
goals:
  - "Find onboarding pain points with concrete examples"
  - "Collect quotable moments for the all-hands reel"
language: "en"
notes: "Interviewees are admins at mid-size companies."

speakers:                      # use the exact names printed by `clipjuicer ingest`
  - id: "Jane Doe"
    name: "Jane Doe"
    role: interviewer          # interviewer lines are shown in amber in captions
  - id: "Sam Lee"
    name: "Sam Lee"
    role: interviewee
    description: "IT admin at a 300-person logistics company"

labels:
  - id: pain_point             # lowercase, no spaces
    name: "Pain point"
    description: "The interviewee describes a concrete problem or frustration during onboarding."
    include_in_output: true    # false = no reel/summary (use for filler)
    merge_adjacent: false      # true = consecutive clips become one
  - id: workaround
    name: "Workaround"
    description: "How they got around a limitation, including tools outside the product."
  - id: off_topic
    name: "Off-topic"
    description: "Small talk, scheduling, technical issues, interviewer setup."
    include_in_output: false

corrections:                   # fix recurring transcription errors in output text
  "Commander": "Camunda"
```

Always keep one `include_in_output: false` catch-all label (e.g. `off_topic`):
every second of the recording must get a label.

## Labeling guidance (applies to labels_draft.json)

- Cover the whole recording with no gaps. Give lead-ins, setup and chatter to the catch-all label.
- Keep output clips tight: the key statement only, usually 10–30 s and rarely over 45 s.
  Start at the first word of the point and end after its last word, using the `[start–end]`
  seconds from the transcript lines.
- `title` is a headline of at most 6 words, written as the takeaway
  ("Permissions screen is confusing"), not the topic ("Permissions").
- `speaker`: copy the name from the transcript line.
- `confidence`: use 0.9+ only for clear-cut, quotable moments. Use below 0.6 when unsure.
- In interviews, insights and stories come from the interviewee. Questions belong to `question` or the catch-all.
