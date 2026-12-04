---
name: design-director
description: Use when building or redesigning a web page, landing page, store, dashboard, lesson or app screen with no strict brand spec. Decides the page's mode first, takes ground, type and corners from real-site data and colour from a script, builds tools as real products, brand and story pages around the subject's main image, writes copy first and checks the page in a real browser. Not for one-line CSS fixes.
---

# Design Director V4.16.1

Goal: usable first, then memorable and fitting. Rules carry ids (`rule:<id>`); why each exists is in CHANGELOG.md (for maintainers, not needed to build).

## How it works

One idea runs through the skill: **decide what kind of page it is, then let real-site data and scripts make the choices a model would otherwise make by habit** (cream ground, serif italic head, small drawn illustration). You make the judgement calls; the scripts make the draws and the checks.

```
brief ─► mode ─► category ─► direction ─► assign.py draws ─► palette.py ─► copy ─► build ─► check.py loop ─► report
         (what a   (how real    (brand/story   (ground, faces,    (colour     (first)            (until nothing    (refs, deviations,
         visitor   sites of     pages only)    corners, nav,      tokens)                         fixable is left)  what check prints)
         does)     this kind                   hero, references)
                   are built)
```

**Mode decides how the page is built.** Two ways:
- **Product way** (`operate`: tools, dashboards, editors; flows: forms, bookings, applications): build the best real product of its kind. Structure comes from a real working screen when one is reachable; no candidates, no decorative object, no violet; colour mostly in the content, the chrome and the primary action.
- **Subject way** (`read`, `transact`: lessons, shops; `persuade`, `experience`: brand, story, art, games): structure is still standard, character comes from the subject. Lessons and shops carry one small object from the subject on one component; brand and story pages are built around the subject's most recognisable image, large (the premium tier: big head, one hero posture, real photographs).

**Who decides what:**

| Decides | What | Read when |
|---|---|---|
| `references/modes.md` | the way of building, standard structure, limits on type size and colour | step 2, your mode only |
| `references/categories.md` | how real sites of this kind look: ground, tone, corners, type, what to borrow | step 3, your category only |
| `references/scenes.md`, `locale.md` | behaviour and states for the scene, market conventions | step 2, your scene only |
| `references/direction.md` | subject inventory, candidates, the contract | step 4–5 (not on product-way pages) |
| `scripts/assign.py` | the direction (or a shortlist of three), ground, faces, corners, nav, hero posture, references; prints the NEXT steps | step 5 |
| `scripts/palette.py` | every colour token and contrast; warns on known default palettes | after step 5 |
| `scripts/photos.py`, `shoot_ref.py` | photographs from the offline library; screenshots of real sites, classified by page kind | when assign.py says so |
| `references/craft.md` | build rules: copy, type, layout, imagery, states | step 6, build |
| `references/review.md`, `defaults.md` | check-pass questions; the "AI default" looks to avoid | step 6, check pass |
| `scripts/check.py` | browser checks at 1440, 375 and 320px with real fonts | step 6, check pass |
| You | inventory, candidates, the pick on brand pages, colour strategy, headline, imagery, copy, the build | throughout |

When a draw and a rule disagree, the rule for your mode wins; record the deviation and say why in the report.

## Steps
1. **Brief** (into meta.json): page, users and context, one primary task, ≤3 secondary tasks, market, scene section. **Mode** <!-- rule:page-modes -->: what does a visitor do on this page? operate · read · transact · persuade · experience. **Category** <!-- rule:category -->: the nearest section of `references/categories.md`.
2. **Mode and scene**: read your section of `references/modes.md`, the matching section of `references/scenes.md`, and `locale.md` for the market.
3. **Category**: read only your section of `references/categories.md`. Note what to borrow and what not to borrow.
4. **Direction**: follow `references/direction.md` steps 1–3: the subject inventory, the rut, 5–7 ranked candidates with job cue and scale into `candidates.json`. **operate pages and flows skip this step** (rule:no-object-in-tools, rule:no-object-in-flows): tools, forms, applications, bookings and government services get no candidates and no object; run step 5 without `--candidates` (add `--flow` for a form or booking).
5. **Choose**: `python3 scripts/assign.py --candidates candidates.json --mode <mode> --category <key> --seed <any word>` (or `--task SLUG` in the benchmark). Then follow `references/direction.md` step 4 and **the NEXT lines the script prints**. <!-- rule:engine-prints-next --> On tool pages also pass the content's scale, so the navigation draw only offers what the page can use: `--views <top-level views> --records <about how many records> --search yes|no` (rule:nav-scale).
   **References** (rule:ref-kind, rule:ref-fit, rule:ref-fallback): `shoot_ref.py` prints each capture's page kind; only a `working_ui` screen can be the structure model, and only after you answer same user / same task / same data in meta.json `ref_fit`. When the real products need a login and nothing passes, build from `categories.md` alone and say so. Take STRUCTURE from a reference, never its SURFACE (rule:borrow-layers).
   Method examples: `references/examples.md`. Copy the method, never their looks.
6. **Copy, build, check**: write the copy first (`references/craft.md`, rule:copy-first), build to `references/craft.md`, then at the check pass read `references/review.md` and run `python3 scripts/check.py index.html --primary "<css of the control that starts the primary task>" --core "<css of the working area>"` (premium pages: `--primary "<hero action>" --premium`). <!-- rule:first-screen-task --> An app that needs its server: run it and pass `--url http://localhost:PORT/...` instead of a file. Figures from the brief or a real source: add `--real-data`. Re-run check.py after each fix until it prints nothing you can fix; there is no limit on check runs (rule:check-until-clean). check.py also flags the default looks it can measure (accent edge bars on any block, slanted or striped edges, gradient panels, coloured glows, tracked caps labels above heads, dotted meta lines, identical icon card rows).
7. **Report** <!-- rule:final-report -->: end your last message in the chat (not only meta.json) with the references you used, their page kind and fit (or the fallback and why), one line each for structure-from-reference and surface-from-subject, every deviation from what assign.py drew or printed with its reason, and what check.py still prints.
