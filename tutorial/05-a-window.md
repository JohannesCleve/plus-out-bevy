---
title: A window
chapter: 5
part: Bevy draws the game
description: Add Bevy to the project and open the game's window.
endsWith: A game crate that uses Bevy to open a navy window called Plus Out, next to the rules crate and its 32 passing tests
minutes: 40
rust: 1.100.1
bevy: 0.20.1
checked: 2026-12-06
step: steps/05-a-window
---

# 5. A window

> ![Pip, happy](images/pip-happy.svg)
>
> **Pip:** The rules are finished, and every one of them is tested. Now for the part you can see! Today Bevy joins the project, and the game gets a window of its own.

Bevy is a game engine written in Rust. An engine does the work that every game needs. It opens a window, reads the mouse and the keyboard, draws a new picture many times a second and plays sound. You write what makes your game special, and the engine does the rest. In this chapter you add a second crate for the game, bring in Bevy, and open a window with the game's name and colour.

**You will end with** a game crate that uses Bevy to open a navy window called Plus Out, next to the rules crate and its 32 passing tests.

## A crate for the game

The rules crate knows nothing about windows, and it should stay that way. Without a screen, all 32 of its tests run in a fraction of a second. The game gets a crate of its own, next to it. In the `plus_out` folder, run:

```bash
cargo new game --name plus_out
```

```text
    Creating binary (application) `plus_out` package
      Adding `game` as member of workspace at `/path/to/plus_out`
```

This time there's no `--lib`, so `cargo` makes a program instead of a library. A program has a `main` function, which runs when you start it. Its root file is `game/src/main.rs`, and the crate is called `plus_out`, after the game. The folder now looks like this:

```text
plus_out/
├── Cargo.toml
├── rust-toolchain.toml
├── core/
│   ├── Cargo.toml
│   └── src/
└── game/
    ├── Cargo.toml
    └── src/
        └── main.rs
```

`cargo new` wrote a program that says hello. Run it:

```bash
cargo run
```

```text
   Compiling plus_out v0.1.0 (/path/to/plus_out/game)
    Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.11s
     Running `target/debug/plus_out`
Hello, world!
```

`cargo run` builds the program and starts it. The workspace holds only one program, so `cargo` knows which one to run.

## Add Bevy

Open `game/Cargo.toml` and add Bevy under `[dependencies]`:

```toml
bevy = { version = "0.20.1", default-features = false, features = ["2d", "ui"] }
```

The braces hold the dependency's settings on one line:

- `version = "0.20.1"` is the Bevy release this series is written for. Chapter 1's Go deeper box about where libraries come from explains what the version allows.
- Bevy is split into parts that you can switch on and off, called **features**. Without any settings, you get its default features: 2D, 3D, user interfaces and audio. `default-features = false` switches those off, and `features = ["2d", "ui"]` switches two of them back on. The game draws flat shapes and buttons, so it doesn't need 3D, and every feature left out is code that never has to compile. Sound gets features of its own in chapter 12.

Then open `Cargo.toml` in the `plus_out` folder, the workspace's own, and add these lines at the end:

```toml
[profile.dev]
opt-level = 1

[profile.dev.package."*"]
opt-level = 3
```

A **profile** is a set of build settings. `cargo build` and `cargo run` use the `dev` profile, which normally doesn't optimize at all. Code compiles fast that way, but runs slowly. That suits the rules crate, but Bevy does a lot of work for every picture it draws, and without optimization it runs far slower than it should.

- `opt-level` says how hard the compiler optimizes, from 0, not at all, to 3, as hard as it can.
- `[profile.dev]` sets your own crates to level 1. That's a little optimization, which hardly slows the compiler down.
- `[profile.dev.package."*"]` sets every dependency to level 3. `"*"` stands for every package that isn't part of the workspace, so Bevy and everything Bevy uses. They compile slower this way, but they compile only once.

On Linux, Bevy needs a few system packages before it can build, such as the files for building against X11 and udev. Bevy's [list of Linux dependencies](https://github.com/bevyengine/bevy/blob/v0.20.1/docs/linux_dependencies.md) has the command for each distribution. On macOS and Windows, what you installed in chapter 1 is enough.

Now build:

```bash
cargo build
```

The first build takes a while. `cargo` downloads Bevy and every crate that Bevy uses, then compiles all of them. On my laptop it compiled 350 crates in a little over five minutes. It ends with a warning:

```text
warning: unused dependency `bevy`
 --> game/Cargo.toml:7:1
  |
7 | bevy = { version = "0.20.1", default-features = false, features = ["2d", "ui"] }
  | ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
```

`cargo` noticed that `game/Cargo.toml` asks for Bevy, but `main.rs` doesn't use it yet. The warning goes away in the next section.

### Why does only the first build take so long?

`cargo` keeps everything it compiles in the `target` folder. Bevy doesn't change from one build to the next, so later builds reuse it and compile only your own crate again. On my laptop that took less than a second. Bevy compiles again only if you change its version, its features or the profiles, or delete `target`.

## Open the window

Replace everything in `game/src/main.rs` with this:

```rust
use bevy::prelude::*;

fn main() {
    App::new().add_plugins(DefaultPlugins).run();
}
```

- `use bevy::prelude::*;` brings in Bevy's prelude, the names that nearly every Bevy program needs, such as `App` and `DefaultPlugins`. The `*` means all of them, so you don't have to name each one.
- `App::new()` makes an empty app. Each method after it changes the app and hands it on, so the calls can follow one another with dots.
- `.add_plugins(DefaultPlugins)` fills the app. A **plugin** is a piece of setup for an app. `DefaultPlugins` is a whole group of them: one opens the window, one reads the keyboard and the mouse, one draws, one keeps the time, and many more.
- `.run()` starts the app, which keeps running until you close its window.

Run it with `cargo run`. A window opens, and the terminal shows Bevy's log, with lines like this one:

```text
2026-12-06T10:00:19.268156Z  INFO bevy_winit::system: Creating new window plus_out (67v0)
```

A few more lines describe your computer and its graphics card. Nothing draws in the window yet. Its title is `plus_out`, the name of the program, because you haven't given it one. Close the window to end the program.

## Make it Plus Out

Replace `main.rs` again, with this:

```rust
use bevy::prelude::*;

fn main() {
    App::new()
        .add_plugins(DefaultPlugins.set(WindowPlugin {
            primary_window: Some(Window {
                title: "Plus Out".into(),
                resolution: (960, 840).into(),
                ..default()
            }),
            ..default()
        }))
        .insert_resource(ClearColor(Color::srgb_u8(0x0B, 0x15, 0x30)))
        .add_systems(Startup, spawn_camera)
        .run();
}

/// One camera draws everything the game shows.
fn spawn_camera(mut commands: Commands) {
    commands.spawn(Camera2d);
}
```

- `DefaultPlugins.set(...)` changes the settings of one plugin in the group. Here that's `WindowPlugin`, which opens the window.
- `primary_window` is the game's main window. It's an `Option`, because a Bevy app can also run without a window, on a server for example. `Some(Window { ... })` asks for one, with these settings.
- `"Plus Out"` is a piece of text, but the title has to be a `String`, a type of text that the window can keep. `.into()` turns a value into the type that's needed where it goes. In the same way, `(960, 840).into()` turns two numbers into the window's size, 960 wide and 840 tall.
- `..default()` fills in every other setting with its default value, just as `..small_puzzle()` filled in a puzzle's fields in chapter 4.
- `insert_resource(ClearColor(...))` sets the colour the window is cleared to before each picture is drawn. It's the game's navy, given as red, green and blue in hexadecimal, from 0 to `0xFF`.
- `.add_systems(Startup, spawn_camera)` tells Bevy to run `spawn_camera` once, when the app starts. That function spawns a camera, which draws what the game shows into the window.

Those are a lot of new words at once. They all come from the way Bevy organizes a game, called **ECS**, short for entity component system:

![Two panels. The world holds entities and resources. One entity is the window, with the components Window and PrimaryWindow. Another is the camera, with Camera2d, Camera, Transform and more. Resources such as ClearColor, Time and ButtonInput exist once each. The schedules panel shows Startup, which runs once and holds the system spawn_camera, and Update, which runs every frame and holds Bevy's own systems. An arrow shows that spawn_camera spawns the camera entity.](images/05-world-and-schedules.svg)

- An **entity** is one thing in the game, such as the window or the camera. An entity is only an ID. The `67v0` in the log line from before is the window's entity.
- A **component** is a piece of data attached to an entity. The window entity has a `Window` component, which holds the title and the size you set. `Camera2d` is a component too. When you spawn it, Bevy adds the other components a camera needs, such as `Camera` and `Transform`, which says where the camera is.
- A **resource** is a value the app holds exactly one of, such as `ClearColor`. Bevy keeps many resources of its own, such as `Time`, the game's clock.
- A **system** is a plain Rust function that Bevy runs. Its parameters say what it needs, and Bevy hands those over when it calls it. `spawn_camera` asks for `Commands`, which it uses to spawn entities. Systems run on schedules. `Startup` runs once, when the app starts, and `Update` runs on every frame.

All of these together live in the world, which the app owns. `commands.spawn(Camera2d)` doesn't add the camera to the world straight away. `Commands` collects changes like this one, and Bevy applies them after the system has finished. That way many systems can run at the same time without getting in each other's way.

<details class="deeper">
<summary>Go deeper: why does Bevy organize a game this way?</summary>

A game has many things that are alike, such as the 25 tiles this game will have, and behaviour that cuts across kinds of thing, such as everything that fades. ECS keeps the game's data like a table, with a row for each entity and a column for each component, and keeps the code in plain functions. A thing is whatever components it has, so giving it a new behaviour means adding a component, not changing a class. And because each system says what it reads and what it changes, Bevy can run systems side by side.

The guide [How Bevy thinks](https://johannescleve.com/guides/how-bevy-thinks/#entities-components-and-systems) explains these ideas in more depth, with a small game of its own. This series meets most of them, one chapter at a time.

</details>

Run `cargo run` again. The window opens at its new size, with the title Plus Out, and filled with the game's navy. The log says so too:

```text
2026-12-06T10:00:27.341861Z  INFO bevy_winit::system: Creating new window Plus Out (67v0)
```

> ![Pip, proud](images/pip-proud.svg)
>
> **Pip:** Your first Bevy window! It's only navy so far, but every picture of the game will be drawn right there.

### Why mut commands?

> ![Pip, curious](images/pip-curious.svg)
>
> **Pip:** Try it without. Change the system's first line to `fn spawn_camera(commands: Commands) {` and run `cargo build`.

```text
error[E0596]: cannot borrow `commands` as mutable, as it is not declared as mutable
  --> game/src/main.rs:20:5
   |
20 |     commands.spawn(Camera2d);
   |     ^^^^^^^^ cannot borrow as mutable
```

`spawn` changes the `Commands` it's called on, because it adds the camera to its list of changes. So `commands` has to be a variable that can change, declared with `mut`, like any other. A system is a plain function, and Rust's usual rules apply to it. Put the `mut` back.

<details class="deeper">
<summary>Go deeper: what's inside DefaultPlugins?</summary>

Dozens of plugins, each with one job. A few of them, in the order the group adds them:

- `LogPlugin` writes the log lines in your terminal.
- `TimePlugin` keeps the `Time` resource up to date.
- `InputPlugin` keeps track of the keyboard and the mouse.
- `WindowPlugin` spawns the window entity, with the settings you gave it.
- `AssetPlugin` loads files such as fonts and pictures.
- `WinitPlugin` talks to your operating system, through a crate called winit. It turns the window entity into a real window on your screen.
- `RenderPlugin` drives your graphics card, through a crate called wgpu.

Which plugins are in the group depends on the features you switched on. With `3d` switched off, for example, the plugins that draw 3D scenes don't get added at all.

Later chapters write plugins of their own, one for each part of the game. A plugin is how a part of a Bevy app adds its systems and resources.

</details>

## Tidy up

Run the two tools again:

```bash
cargo fmt
cargo clippy
```

The first `cargo clippy` checks Bevy as well, so it takes about a minute. After that it only checks your own crates. `cargo test` still runs the rules crate's 32 tests. The game crate has none yet:

```text
test result: ok. 32 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
```

Commit your work:

```bash
git add .
git commit -m "Open the game's window"
```

## Make it yours

Two small challenges to try on your own. Chapter 6 works the same with or without them.

1. **Quit with Escape.** Write a system that ends the game when Escape is pressed, and run it on every frame. A system can ask for `Res<ButtonInput<KeyCode>>`, the state of the keyboard, and for `MessageWriter<AppExit>`, which sends the message that ends the app.
2. **Count the frames.** Bevy keeps a resource called `FrameCount`, in `bevy::diagnostic`. Write a system that logs every 60th frame with `info!`, which works like `println!` but writes a log line. How much time passes between two lines?

<details>
<summary>Show the answers</summary>

1. Add this line below the one that adds `spawn_camera`:

   ```rust
           .add_systems(Update, quit_on_escape)
   ```

   And the system, at the end of `main.rs`:

   ```rust
   /// Ends the game when Escape is pressed.
   fn quit_on_escape(keys: Res<ButtonInput<KeyCode>>, mut exit: MessageWriter<AppExit>) {
       if keys.just_pressed(KeyCode::Escape) {
           exit.write(AppExit::Success);
       }
   }
   ```

   `Res` lets a system read a resource. `just_pressed` is true only on the frame in which the key went down, not for as long as it's held. `AppExit::Success` ends the app with no error.

2. Add `use bevy::diagnostic::FrameCount;` at the top, this line below the one that adds `spawn_camera`:

   ```rust
           .add_systems(Update, report_frames)
   ```

   and the system, at the end of `main.rs`:

   ```rust
   /// Reports every 60th frame.
   fn report_frames(frames: Res<FrameCount>) {
       if frames.0.is_multiple_of(60) {
           info!("frame {}", frames.0);
       }
   }
   ```

   `FrameCount` is a struct with a single field that has no name, and `.0` reads it. Run `cargo run`:

   ```text
   2026-12-06T10:00:41.249489Z  INFO plus_out: frame 0
   2026-12-06T10:00:42.033713Z  INFO plus_out: frame 60
   2026-12-06T10:00:42.837777Z  INFO plus_out: frame 120
   ```

   On my laptop the lines came about 0.8 seconds apart. Bevy waits until the screen is ready for each new picture, so how fast the frames come depends on your screen.

</details>

## Recap

- `cargo new game --name plus_out` made a second crate, a program, next to the rules crate.
- Bevy is a dependency with only the features the game needs, and the `dev` profiles optimize it, so the game runs smoothly while your own code still compiles fast.
- An app is built from plugins. `DefaultPlugins` brings the window, input, drawing and much more, and `.set` changes one plugin's settings.
- In ECS, entities are the things in the game, components hold their data, resources exist once each, and systems are functions that Bevy runs on schedules such as `Startup` and `Update`.
- `Commands` spawns entities, such as the camera that draws into the window.

The finished code for this chapter is in [`steps/05-a-window`](https://github.com/JohannesCleve/plus-out-bevy/tree/main/tutorial/steps/05-a-window). If something behaves differently on your machine, compare your files with those.

> ![Pip, wink](images/pip-wink.svg)
>
> **Pip:** An empty navy window makes a fine stage. In the next chapter the board steps onto it: 25 tiles, drawn from the rules crate you wrote.
