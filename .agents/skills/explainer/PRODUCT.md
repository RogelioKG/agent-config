# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Static HTML opened from `file://`, no build step, no TypeScript, no fetch. Pages are short files (template `assets/page.html`) holding only markdown content and an `explainer({...})` config; they load the shared shell with `<script src="../_explainer/explainer.js">`. The shell (`assets/explainer.js` + `assets/explainer.css`) pulls Vue 3, marked and Tailwind from CDN and is synced into `<root>/_explainer/` by `scripts/build_index.py`, which also regenerates `<root>/index.html` (All Topics). Each tree is defined once in `<root>/<topic>/_tree.js`, loaded by script tag.

## Users

The skill's owner: an engineer facing an unfamiliar, sprawling system (computing, electronics, or science) who wants to understand its core thoroughly, with every step followable; length is whatever that takes. Pages are read once or twice, usually distilled into personal notes afterwards, and may then be deleted.

## Product Purpose

Re-derive a system as a path with no logical jumps, so that after reading the reader can reason with it (checked by self-check questions at the end of the page). The content follows the knowledge's own structure, nested to any depth.

## Positioning

Unlike ordinary documentation, every component enters as the answer to a stated problem; unfamiliar functions and structs are introduced in place (signature, parameters, return value) before they are used; source code is excerpted where it is discussed, so the reader never jumps elsewhere; figures sit next to the text they support, one small figure per state change; large systems are a tree of pages connected by the contracts each part promises.

## Operating Context

Opened locally in the default desktop browser (`file://`). Delivered as soon as it renders cleanly; reviewed only when the reader asks. Revised in place when the reader gets stuck, when a branch is expanded, or when a child page is added to the tree.

## Capabilities and Constraints

- Capabilities: nested sections (h2, h3, deeper headings, numbered steps) where h3 and below collapse, with collapse-all / expand-all so the collapsed page reads as an outline; table of contents that expands its target; tree navigation (breadcrumb, child links, ✅ / ⬜ status markers); captioned code excerpts; optional reveal; inline figures drawn at a given step; term recall (hover shows a term's definition after its first use); end-of-page self-check questions whose hidden answers show the reasoning path; interactive examples and infographics only when each answers a specific question
- Content is Chinese prose with English technical terms; long-form technical reading with code, addresses, and numbers
- Must work from `file://`: no fetching local files
- Shell and per-page code must be token-economical

## Product Principles

1. No jumps beats looking good.
2. Interaction exists only to explain a mechanism.
3. Tension comes from cause and effect, not decoration.
4. Abstractions must not leak.

## Accessibility & Inclusion

Light and dark modes. Reveals and interactive examples operable by keyboard. Animation respects `prefers-reduced-motion`.
