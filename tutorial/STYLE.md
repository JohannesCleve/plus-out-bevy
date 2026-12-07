# How the tutorial is written

This guide is for anyone who writes or changes a chapter, person or agent. It covers the voice, the shape of a chapter and the rules that keep every command, output and picture true. [README.md](README.md) says what each file is for, and [tools/README.md](tools/README.md) says how to check a chapter.

When this guide and a chapter disagree, the newest chapter shows the intent. Fix the guide.

## The reader

The reader can program in some language, but Rust and Bevy are new to them. By the end of the series they should be able to make a small game of their own. Each chapter teaches what its code needs, and no more.

Keep the reader moving. Something visible happens every few minutes: a test passes, an error appears on purpose, the window changes. No stretch of the chapter is only words.

## Pip

Pip is the series' teacher, a plain rounded gold star with a face. He has no props and no pocket. He is "he". His personality shows in his moods and in what he says.

He speaks only in a blockquote that starts with his picture. The picture's file name is his mood:

```markdown
> ![Pip, curious](images/pip-curious.svg)
>
> **Pip:** Find out! In `page.rs`, change `PreStartup` to `Startup`, and run the game.
```

- A Pip line is one to three short sentences, spoken to "you". He is warm and a little excited, and he may use an exclamation mark.
- He reacts, asks the reader to try something, owns up to a mistake he once made, or teases what comes next. He never carries a step the prose needs. A reader who skips every blockquote can still follow the chapter.
- The prose around him is his voice too, but calm and exact. Jokes stay in the blockquotes.
- A chapter has four to seven asides. Put prose between any two.

His eight moods, each a picture in `images/`:

| Mood | Use it for | From the chapters |
| --- | --- | --- |
| happy | the opening of every chapter, and moments of delight | "Welcome back! Last time the board got its size. Today it gets 25 cells, and you get to tap them." |
| curious | asking the reader to try or predict something | "Rust checks every `match` for you. Delete the `_ => Some(Hint::OffTrack),` line and run `cargo build`." |
| thinking | a picture for an idea that's hard to see | "It's like hiding a path in a maze by walking it first. You know the way out, because you walked in." |
| surprised | a result that looks like magic, or a striking number | "Twenty-five tiles, and you never said where a single one goes. The grid did all the work!" |
| proud | a milestone the reader just reached | "That's a real Plus Out board, and every number on it comes from rules you wrote yourself!" |
| oops | breaking something on purpose, or a mistake Pip made | "That missing semicolon matters. I once put one after the closing brace of `Board { ... }`, and the compiler stopped me right there." |
| calm | reassurance | "I ran every command in this series with exactly this version." |
| wink | the teaser that ends a chapter | "The board looks ready to play, but click a tile and nothing happens." |

All eight are cut from one sheet, `tools/pip/mood-sheet.html`. Only the eyes, the brows, the mouth and a slight tilt change between moods. To add a mood, draw it on the sheet, then run `tools/pip/split_moods.py`, as [tools/README.md](tools/README.md) shows.

## Voice and sentences

- Write to "you", in the present tense. "We" fits work done together ("before we write any code"), and "let's" belongs to Pip.
- Write short sentences with one idea each. A longer sentence is fine when it carries a fact with its reason.
- Use no em or en dashes. Use a full stop or a comma instead. Use no semicolons in prose.
- Contractions are welcome: "don't", "it's", "you'll".
- Be concrete. Name the file, the line and the number: "eight tiles down the right side", not "some tiles".
- Never call a step simple, easy or obvious.
- Spell the British way, with -ize: colour, centre, licence (the noun), favourite, grey, maths, neighbour, but optimize and organize. Code, crate names and tool output keep their own spelling, such as `Color`, `JustifyContent::Center` and `[unoptimized + debuginfo]`.
- A `##` heading names a task or a thing, in a few words: "Add Bevy", "The game's font", "Numbers from the rules". A `###` heading is a question the reader would ask: "Why mut commands?", "What if Bevy can't find the font?".

`tools/check_prose.py` finds dashes, American spellings and -ise forms. `tools/check.sh` runs it on every chapter.

## The shape of a chapter

Every chapter follows this order. Start a new chapter from a copy of the newest one.

1. The front matter. [README.md](README.md) lists its fields.
2. The title, as `# 6. Draw the board`.
3. Pip, happy. In two or three sentences he recalls the last chapter and says what this one brings.
4. One paragraph on what the chapter builds, in the stages the reader will see. When the result can be seen, end it with "This is where the chapter ends:" and the final picture.
5. **You will end with** and the same words as `endsWith` in the front matter.
6. The task sections, each a `##`. Each one:
   - says which file to open and where the new code goes: "Open `game/Cargo.toml` and add this line below the one for Bevy:";
   - shows the code, a whole file when it's new and only the new lines when it grows, indented as they sit in the file;
   - explains it in bullets that each start with the code they're about, one bullet per new idea;
   - runs it and shows what happens, as output in a `text` block or as a picture, and says what to notice. A warning that a later step clears is shown and named: "Nothing reads the session yet. The board will, so leave the warnings for now."
7. The reader's questions, each a `###` right after the step it's about. The answer takes a few sentences, and the best answer is an experiment.
8. At least one experiment that breaks the code on purpose. Pip, oops or curious, says what to change. The chapter shows the real output, explains it and ends with "Put … back." Pick breakages that teach the reader to read an error they will meet on their own.
9. A Go deeper box, where more depth would slow the main path.
10. `## Tidy up`: `cargo fmt`, `cargo clippy`, the summary lines of `cargo test`, and a commit whose message is the chapter's title.
11. `## Make it yours`. It opens with "Two small challenges to try on your own. Chapter 7 works the same with or without them.", with the next chapter's number. The challenges are numbered, each with a bold title. The answers sit in `<details>` with the summary "Show the answers". When the next chapter's pictures depend on the code, the answers end by putting the changes back.
12. `## Recap`: one bullet per idea, in the words the chapter made bold.
13. The step link: "The finished code for this chapter is in [`steps/NN-name`](https://github.com/JohannesCleve/plus-out-bevy/tree/main/tutorial/steps/NN-name). If something behaves differently on your machine, compare your files with those."
14. Pip, wink: what is still missing, and what the next chapter makes of it.

A chapter takes a reader 25 to 60 minutes. Put your estimate in `minutes`. Chapter 13 is the one exception at 75 minutes: a shader needs more explaining than Rust code, and its code can't be cut without changing chapters 14 and 15. Keep its estimate honest rather than trimming it to fit.

## Terms and depth

- A new term is bold where it's explained. It gets one short explanation, enough for the code in front of the reader.
- Every bold term has an entry in `glossary.yml` under its chapter, with its `kind` and what it `means`. The site's build fails when a chapter doesn't write one of its glossary terms in bold. A bold word missing from the glossary fails nothing, so add each one yourself.
- Teach each big idea once, in the chapter that first needs it. After that, point back to it: "like `ClearColor` in chapter 5".
- When the game's code is an example of a general idea, name the idea once, such as row-major order or a single source of truth. It gives the reader a word to search for.
- A line the reader must type but can't yet connect to anything gets a `###` question or a Go deeper box, not one sentence. After chapter 1, the first reader still wondered how the toolchain's `channel` differs from the `edition`, and which `resolver` to choose.
- Optional depth sits in `<details class="deeper">`, with a summary that starts "Go deeper:". The chapter makes sense to a reader who never opens one. Link out to official sources, such as the Rust book, Bevy's docs or MDN.
- The answer to a small puzzle sits in `<details>`, so the reader can think first.

## Code and output

- Every command and every output is real. It comes from the chapter's replay, which applies the chapter's code in order and runs its commands. Nothing is typed by hand.
- A `bash` block is what to type. A `text` block is output. A `rust` or `toml` block is code, and so is an `html` block, a page, and an `sh` block, a shell script file.
- A `text` block may leave lines out, and a line of three dots marks the gap. Every line it shows comes from a run. The replays write the work folder as `/path/to/plus_out`, so no output shows a real home folder.
- A test may be shown without its module's indentation. Any other block is shown as it sits in the file.
- Every snippet passes `cargo fmt --check`. Each step folder is a complete workspace that builds and passes its tests, and the replay writes it.
- Check every fact about Bevy, Rust, Cargo or Astro against the version the front matter names. Read the tagged examples and crate sources in `~/.cargo/registry/src/*/bevy-<version>/` and `bevy_*-<version>/`. Never write Bevy code from memory, because Bevy changes its API every few months.
- Links out of a chapter are full URLs. The site refuses a relative link.

## Pictures

- A picture of the game is a native screenshot, saved as PNG during the replay at twice the window's size. `tools/shot.rs` makes the window 560 by 560 points, which gives 1120 by 1120 pixels. Never use a browser screenshot or a JPEG, because both look soft on a high-density screen.
- A diagram is an SVG, drawn by the chapter's `tools/make_diagrams_NN.py`. All diagrams share one look:
  - a navy background `#0B1530`, raised panels `#16244A` and lines `#3D4F7F`;
  - cream text `#F7ECD6` and dim captions `#9AA8CC`, in Fredoka at weight 600 (`Fredoka, ui-rounded, system-ui, sans-serif`);
  - lime `#C6FF2E` for what's new, or for what the reader's own code defines;
  - at most 684 wide, with rounded corners;
  - a `<title>`, and a `<desc>` that describes the whole picture in words.
- Every picture has alt text that says what it shows, with counts that are right: "Eight tiles down the right side now show the numbers 2 and 3". Count again after every change to the picture.
- A picture's file name starts with its chapter's number, such as `06-board.png`.

## Writing a chapter

1. Wait for the go-ahead. The first reader reads and tests each chapter before the next one is written, and a go-ahead names one chapter.
2. Read the previous chapter and its step folder. Then read the finished game in `core/` and `game/`, which is where the series ends. Every chapter moves the reader's code closer to it. [README.md](README.md) lists what earlier chapters left for later.
3. Write the chapter and its replay together. Move the chapter's entry out of `coming` in `series.yml`, and add its terms to `glossary.yml`.
4. Run the replay with `--write-step`, then `tools/check.sh NN` until it passes. Build the site, which checks links and the glossary.
5. Read the chapter once more as the reader, and compare every picture with its alt text.
6. Commit. A push needs the owner's yes, and so does a redeploy of the site.
