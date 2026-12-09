#!/usr/bin/env bash
# Checks tutorial chapters against what really happens.
#
# For each chapter it checks the prose for the slips STYLE.md rules out,
# redraws the diagrams and compares them with tutorial/images,
# replays the chapter and checks that the reader's files equal the step folder,
# then checks the chapter's code blocks and outputs against the replay. Pictures
# the replay takes are compared too, but a difference there is only reported,
# because a screen with another scale factor draws other pixels.
#
# Replays 05 and up run the game, so windows open and close on the screen.
# Cargo works offline. Outputs go to target/tutorial-out/NN.
#
# Usage: tutorial/tools/check.sh [NN ...]    (chapter numbers such as 03; default all)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
TUTORIAL="$ROOT/tutorial"
export CARGO_NET_OFFLINE=true

# Code blocks a chapter shows that no replay can produce, by their first line.
allowed() {
    case "$1" in
        04) printf '%s\n' "pub enum Option<T> {" ;;   # the standard library's own definition
        05) printf '%s\n' "plus_out/" ;;              # a folder tree
        06) printf '%s\n' "game/" ;;                  # a folder tree
        15) printf '%s\n' "/// Returns the path to the directory used for application settings. This version" ;;  # Bevy's own source
    esac
}

check_chapter() {
    local nn="$1" out="$ROOT/target/tutorial-out/$1" ok=0
    local chapter
    chapter="$(ls "$TUTORIAL/$nn"-*.md)"
    local step="$TUTORIAL/$(sed -n 's/^step: //p' "$chapter")"
    rm -rf "$out"
    mkdir -p "$out/diagrams"
    echo "== chapter $nn: $(basename "$chapter")"
    python3 -I "$HERE/check_prose.py" "$chapter" || ok=1

    if [ -e "$HERE/make_diagrams_$nn.py" ]; then
        python3 -I "$HERE/make_diagrams_$nn.py" "$out/diagrams" > /dev/null
        for svg in "$out/diagrams"/*.svg; do
            if cmp -s "$svg" "$TUTORIAL/images/$(basename "$svg")"; then
                echo "same diagram: $(basename "$svg")"
            else
                echo "FAIL diagram differs: $(basename "$svg")"
                ok=1
            fi
        done
    fi

    # Each experiment's patch must name a heading of the chapter and still apply
    # to the step. Run from the root, git apply skips nothing.
    local ids
    ids="$(sed -n 's/^### //p' "$chapter" | tr 'A-Z ' 'a-z-' | tr -cd 'a-z0-9_\n-')"
    for patch in "$TUTORIAL/experiments/$(basename "$chapter" .md)"/*.patch; do
        [ -e "$patch" ] || continue
        local id
        id="$(basename "$patch" .patch)"
        if ! grep -qxF "$id" <<< "$ids"; then
            echo "FAIL no heading with the id of experiments/$(basename "$chapter" .md)/$id.patch"
            ok=1
        elif git -C "$ROOT" apply --check --directory="tutorial/$(sed -n 's/^step: //p' "$chapter")" "$patch"; then
            echo "experiment applies: $id"
        else
            echo "FAIL experiment no longer applies: $id"
            ok=1
        fi
    done

    if [ ! -e "$HERE/replay_$nn.py" ]; then
        echo "no replay, so running the step folder's tests"
        if (cd "$step" && CARGO_TARGET_DIR="$out/target" cargo test -q > "$out/test.txt" 2>&1); then
            grep "^test result" "$out/test.txt"
        else
            echo "FAIL cargo test in $step"
            ok=1
        fi
        return $ok
    fi

    python3 -I "$HERE/replay_$nn.py" "$ROOT" "$out/replay" > "$out/replay.log" 2>&1 || {
        echo "FAIL replay stopped, see $out/replay.log"
        return 1
    }
    grep "matches the step folder" "$out/replay.log" | sed 's/^/  /'
    if grep -q "matches the step folder: False" "$out/replay.log"; then
        echo "FAIL the reader's files differ from $step"
        ok=1
    fi

    local allow=()
    while IFS= read -r line; do allow+=("$line"); done < <(allowed "$nn")
    if [ ${#allow[@]} -gt 0 ]; then
        python3 -I "$HERE/check_chapter.py" "$chapter" "$HERE/replay_$nn.py" "$out/replay" "$step" --allow "${allow[@]}" || ok=1
    else
        python3 -I "$HERE/check_chapter.py" "$chapter" "$HERE/replay_$nn.py" "$out/replay" "$step" || ok=1
    fi

    for png in "$out/replay/$nn"-*.png; do
        [ -e "$png" ] || continue
        local kept="$TUTORIAL/images/$(basename "$png")"
        [ -e "$kept" ] || continue
        if cmp -s "$png" "$kept"; then
            echo "same picture: $(basename "$png")"
        else
            echo "note: picture differs, have a look: $(basename "$png")"
        fi
    done
    return $ok
}

chapters=("$@")
if [ ${#chapters[@]} -eq 0 ]; then
    for file in "$TUTORIAL"/[0-9][0-9]-*.md; do
        name="$(basename "$file")"
        chapters+=("${name:0:2}")
    done
fi

failed=()
for nn in "${chapters[@]}"; do
    check_chapter "$nn" || failed+=("$nn")
done
if [ ${#failed[@]} -gt 0 ]; then
    echo "FAILED: ${failed[*]}"
    exit 1
fi
echo "all checked: ${chapters[*]}"
