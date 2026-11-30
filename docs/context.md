# Context and labels

The context says what your recordings are about and which **labels** each moment can
get. Labels decide what ends up in clips, reels and summaries. Pass the same context to
every command with `--context`.

**Contents:** [Three ways to give context](#three-ways-to-give-context) ·
[Presets](#presets) · [YAML reference](#yaml-reference) · [Examples](#examples)

## Three ways to give context

| Format | Example | Labels come from | Best for |
|--------|---------|------------------|----------|
| Inline text | `--context "Sales calls from Q1" --preset sales-call` | `--preset` | Quick one-off runs |
| Markdown/text file | `--context notes.md --preset conference` | `--preset` | Detailed notes, standard labels |
| YAML file | `--context context.yaml` | the file | Custom labels, speakers, repeated use |

Start a YAML file from a preset with `clipjuicer init-context --preset interview -o context.yaml`.

## Presets

| Preset | Labels | Speakers |
|--------|--------|----------|
| `conference` | intro, keynote, demo, qa, off_topic | — |
| `tutorial` | intro, concept, demo, tip, summary, off_topic | — |
| `interview` | intro, question, answer, story, insight, reaction, off_topic | interviewer + interviewee |
| `podcast` | intro, topic, story, insight, sponsor, off_topic | host + guest |
| `sales-call` | intro, discovery, demo, objection, close, off_topic | — |
| `event` | arrival, speech, performance, reaction, off_topic | — |

`off_topic` and `sponsor` are excluded from output: they never get a reel or a summary.

## YAML reference

Top-level fields: `project_name` (required), `description`, `video_type`, `audience`,
`goals` (list), `language` (default `en`), `notes`, `speakers`, `labels` (required),
`corrections`.

### Label fields

| Field | Required | Description |
|-------|----------|-------------|
| `id` | Yes | Lowercase slug with no spaces, e.g. `key_insight` |
| `name` | Yes | Display name, e.g. "Key Insight" |
| `description` | Yes | What the model reads to classify moments. Be specific |
| `include_in_output` | No | `false` means no reel and no summary (default `true`) |
| `merge_adjacent` | No | Merge consecutive segments with this label (default `true`) |
| `color` | No | Hex color for reference (default `#6B7280`) |

Every second of a recording gets a label, so always keep one catch-all label with
`include_in_output: false`, such as `off_topic`.

### Speaker fields

| Field | Required | Description |
|-------|----------|-------------|
| `id` | Yes | Identifier. With an imported transcript, use the name exactly as the transcript shows it |
| `name` | No | Display name |
| `role` | No | `interviewer` or `interviewee`. Insight labels favour interviewees, and interviewers show in amber in captions |
| `description` | No | Background the model should know |

When speakers are defined, labeling favours interviewee content and summaries attribute
quotes by name. Diarization runs only for recordings without a transcript, and only when
the [optional dependency](cli.md#configuration) is installed.

### Corrections

Fix recurring transcription mistakes in all output text. Matching is on whole words and
ignores case:

```yaml
corrections:
  "Commander": "Camunda"
```

## Examples

<details>
<summary>Interview with speakers</summary>

```yaml
project_name: "AI Research Interview"
description: "Interview with Dr. Sarah Chen about LLM reasoning."
video_type: "interview"
audience: "AI practitioners"
language: "en"
goals:
  - "Extract the most quotable insights from the interviewee"
  - "Build a highlight reel of strongest moments"
notes: "Focus on what the interviewee says, not the host questions."

speakers:
  - id: host
    name: "Alex Rivera"
    role: interviewer
    description: "Host of the AI Research podcast"
  - id: guest
    name: "Dr. Sarah Chen"
    role: interviewee
    description: "Principal researcher, expert in reasoning"

labels:
  - id: insight
    name: "Insight"
    description: >
      A notable insight or surprising claim from the interviewee.
      Should be compelling as a standalone clip.
    merge_adjacent: false
    color: "#F59E0B"
  - id: story
    name: "Story"
    description: "A personal anecdote or case study from the interviewee."
    color: "#8B5CF6"
  - id: off_topic
    name: "Off-topic"
    description: "Filler, small talk, or irrelevant content."
    include_in_output: false
    color: "#EF4444"
```
</details>

<details>
<summary>Conference talks without speakers</summary>

```yaml
project_name: "Dev Conference 2025 — Day 1"
description: "Three talks on AI tooling, platform engineering, and performance."
video_type: "conference talk"
audience: "software engineers"

labels:
  - id: highlight
    name: "Highlight"
    description: "A memorable or quotable statement, surprising revelation, or emotional peak."
    merge_adjacent: false
  - id: off_topic
    name: "Off-topic"
    description: "Technical issues, long pauses, or content not useful in a reel."
    include_in_output: false
```
</details>

<details>
<summary>User research with custom themes</summary>

```yaml
project_name: "Onboarding research — Nov 2024"
description: "Customer interviews about the first week with the product."
speakers:
  - id: "Jane Doe"        # exact name from the Zoom transcript
    role: interviewer
  - id: "Sam Lee"
    role: interviewee
labels:
  - id: pain_point
    name: "Pain point"
    description: "The interviewee describes a concrete problem or frustration during onboarding."
    merge_adjacent: false
  - id: workaround
    name: "Workaround"
    description: "How they got around a limitation, including tools outside the product."
  - id: off_topic
    name: "Off-topic"
    description: "Small talk, scheduling, technical issues, interviewer setup."
    include_in_output: false
```
</details>
