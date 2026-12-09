# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/).

## [1.0.2] - 2026-12-09

### Fixed

- `Brolly.toast({ title, detail, tone })` now accepts an options object instead of rendering `[object Object]` with the default `info` tone. `toast()` was only implemented as the canned-voice helper `(key, extra)`, so an object was treated as a voice key and its `detail`/`tone` were dropped. The kit's own previews use the options form throughout, so every copied example rendered a broken toast. Voice keys (`Brolly.toast('saved')`) and voice-key overrides (`Brolly.toast('saved', { detail })`) behave as before. `docs/api.md` now documents both shapes.

## [1.0.1] - 2026-12-08

### Fixed

- `Brolly.Bloom.open()` keeps every root of a string `panel`: markup with more than one top-level node is wrapped in a container instead of silently truncating to the first element, and a text-only panel no longer throws.
- `Brolly.Field.html()` emits the `.br-field__msg` slot that `setInvalid()` writes into, and `setInvalid()` creates it when missing, sets `aria-invalid` and `aria-describedby`, gives the message `aria-live="polite"`, and clears all of it again on a valid field. An empty slot takes no vertical space.
- `Brolly.Bloom` menus focus the last item on `ArrowUp` when no item is focused, instead of the second-to-last.
- A queued `Brolly.Island.show()` / `Brolly.toast()` handle stays live while it waits: `update()` folds into the toast that will be shown, and `close()` cancels it instead of silently doing nothing.
- Fields: an empty `.br-field__msg` no longer adds 8px of space.

## [1.0.0] - 2026-11-19

Initial public release.

### Added

- 29 components with tokens, four themes, 44 hairline icons, motion, sounds, and keyboard support.
- Plain CSS/JS distribution: `dist/brolly.css`, `dist/brolly.js`, and `dist/brolly.esm.js`.
- `dist/brolly.inline.css`, a single CSS file with the five WOFF2 fonts embedded.
- Component gallery generated from `design/previews/`, with theme switching and live previews.
- Eight standalone example tools: tasks, notes, habits, focus, library, expenses, journal, and flashcards.
- API reference for the core object and `Brolly.sun`, plus design guidance for behaviour, motion, voice, and accessibility.
- Playwright checks for previews, interactions, the ESM build, and every example.
- MIT license and a reproducible, dependency-free build script.

### Fixed

- Short pages now fill the viewport, and the page background is painted on `html`/`body`, so no white strip appears below the gradient.
- The expenses example's date field now stacks its resolved-date line below the input instead of overlapping adjacent controls.
- Charts handle all-zero series without dividing by zero.
