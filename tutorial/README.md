# Plus Out in Bevy, the tutorial

The chapters of the tutorial series, written as Markdown first. They move to the Astro site on johannescleve.com later.

## What is here

- `01-set-up.md` is chapter 1. Each chapter is one file, numbered.
- `steps/01-set-up/` is the reader's project as it stands at the end of chapter 1. Every step folder is a complete workspace that builds and passes its tests on its own.
- `images/` holds the pictures. `pip-<mood>.svg` are Pip's eight moods. `01-*` belong to chapter 1.

## How to test a chapter

Follow the chapter in an empty folder outside this repository, exactly as a reader would. At the end, compare your files with the chapter's step folder. To check the step folder itself, run this inside it:

```bash
cargo test
```

## Conventions

These keep the move to Astro mechanical.

- **Front matter** gives each chapter its `title`, `chapter` number, `part`, a one-line `description`, `endsWith` (what the reader has at the end), `minutes`, the `rust` and `bevy` versions, the date the steps were last `checked`, its `step` folder, and the `next` chapter's title.
- **Pip speaks in a blockquote that starts with his picture.** The file name of the picture is his mood, for example `![Pip, curious](images/pip-curious.svg)`. The rest of the chapter is Pip's voice too. The blockquotes are his asides, jokes and reactions.
- **The reader's own questions are `###` headings** phrased as questions, such as "Why not start with Bevy?". The text under them answers in a few sentences.
- **Answers to small puzzles sit in `<details>`**, so the reader can think first.
- **Every command and every output is real.** Outputs were captured with Rust 1.100.1. A `text` code block shows output, and a `bash` block shows what to type.
