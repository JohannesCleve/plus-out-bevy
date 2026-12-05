# Plus Out in Bevy, the tutorial

The chapters of the tutorial series, written in Markdown. The site at johannescleve.com reads them straight from this folder.

## What is here

- `01-set-up.md` is chapter 1 and `02-the-board.md` is chapter 2. Each chapter is one file, numbered.
- `steps/01-set-up/` is the reader's project as it stands at the end of chapter 1, and `steps/02-the-board/` at the end of chapter 2. Every step folder is a complete workspace that builds and passes its tests on its own.
- `series.yml` is what the site says about the series as a whole: its title, a one-line summary, its tags, the address of the finished game, and the chapters still to come.
- `glossary.yml` lists every term the series explains, with the chapter that explains it. Terms for chapters not written yet are in it too, so no chapter forgets one.
- `images/` holds the pictures. `pip-<mood>.svg` are Pip's eight moods. A picture that belongs to one chapter starts with that chapter's number, such as `01-cell-index.svg`.

## How to test a chapter

Follow the chapter in an empty folder outside this repository, exactly as a reader would. At the end, compare your files with the chapter's step folder. To check the step folder itself, run this inside it:

```bash
cargo test
```

## Conventions

These keep the move to Astro mechanical.

- **Front matter** gives each chapter its `title`, `chapter` number, `part`, a one-line `description`, `endsWith` (what the reader has at the end), `minutes`, the `rust` and `bevy` versions, the date the steps were last `checked`, and its `step` folder. To start a chapter, move its `title`, `part` and `description` out of the `coming` list in `series.yml`.
- **Pip speaks in a blockquote that starts with his picture.** The file name of the picture is his mood, for example `![Pip, curious](images/pip-curious.svg)`. The rest of the chapter is Pip's voice too. The blockquotes are his asides, jokes and reactions.
- **The reader's own questions are `###` headings** phrased as questions, such as "Why not start with Bevy?". The text under them answers in a few sentences.
- **Answers to small puzzles sit in `<details>`**, so the reader can think first.
- **A new term is bold where it's explained**, and it gets only as much explanation as the code in front of the reader needs. Every such term has an entry in `glossary.yml` under that chapter. The site checks that the chapter writes the term in bold, and builds its glossary page from the file.
- **Optional depth sits in `<details class="deeper">`**, with a summary that starts "Go deeper:". The chapter must make sense to a reader who never opens one.
- **When the game's code is an example of a general idea, name the idea once**, such as row-major order. It gives the reader a word to search for and a pattern to reuse in their own games.
- **Each chapter ends with "Make it yours"** before the recap: one or two small challenges, with the answers in `<details>`. Later chapters must work with or without them.
- **Links out of the chapter are full GitHub URLs**, such as the link to a step folder, so they work on GitHub and on the site alike. The site's build refuses a relative link in a chapter.
- **Every command and every output is real.** Outputs were captured with Rust 1.100.1. A `text` code block shows output, and a `bash` block shows what to type.
