# Change the handbook

## When to use

You want to change this handbook site: add or edit one of its own pages, add a reference page that is generated from repository files, or add or redraw a diagram. The handbook is built from files under `handbook/`; it needs no running stand and never writes to one. A change to the platform itself is a different task: start with [Change process](change-process.md).

## Level and prerequisites

Level: basic. You write Markdown; for a diagram you also write a short text source, for a generated page you read a small Python module.

Read first:

- [Change process](change-process.md) for the order of checks and what needs approval.
- [Architecture, Status labels](../architecture/index.md#status-labels): every statement about the state of the project in a page carries a label.
- [Diagram catalog](../diagrams/index.md) to see which diagram already exists and where its facts are.
- [Handbook tests](../engineering/tests.md) for what the tests of `handbook/tests/` look at.
- The sections "Языки", "Схемы и медиа" and "Проверки" of the [handbook README](../../README.md#языки) (the README is in Russian; the commands in it are not).

## Files in edit order

### An own page and its translation

1. `handbook/docs/<section>/<name>.md`: the page. Its language is set by the first matching pattern of `handbook/languages.toml:17` (`patterns`) for English sections and `handbook/languages.toml:13` (`patterns`) for Russian ones. Open [the file](../../languages.toml).
2. `handbook/docs/<section>/<name>.ru.md` or `<name>.en.md`: the translation, next to the page, in the other language ([handbook README](../../README.md#языки), `handbook/README.md:38` (`x.ru.md`)). Headings keep the same levels and carry an explicit id equal to the anchor of the main page, code blocks and link targets are the same. `handbook/tests/test_translations.py:108` (`pair_problems`) lists every difference.
3. `handbook/zensical.toml` and `handbook/zensical.en.toml`: one `nav` entry in each, same place, label in the language of the config. `handbook/tests/test_site_configs.py:54` (`test_nav_shape_matches_in_nesting_and_order`) fails when the two navs differ in shape. Open [the Russian config](../../zensical.toml) and [the English config](../../zensical.en.toml).

### A generated reference page

1. `handbook/tools/gen_reference.py:335` (`gen_alerts`): a function that reads repository files and returns the Markdown of the page. Use it as the model; the title, the line "Generated at build time from ..." and the table helpers are in the same module. Open [the file](../../tools/gen_reference.py).
2. `handbook/tools/gen_reference.py:686` (`gen_alerts`): the call in `generate` that writes the page to its path in the stage folder.
3. `handbook/docs/reference/alerts.md:3` (`generated`): a stub page with the same path. The build puts the generated page over the stub. Open [the stub](../reference/alerts.md).
4. `handbook/tests/test_gen_reference.py:18` (`PAGES`): add the path; `handbook/tests/test_gen_reference.py:210` (`test_alerts`) shows a test of one page on the fixture repository `handbook/tests/fixtures/gen_reference/`. Open [the test](../../tests/test_gen_reference.py).
5. The nav entries of both configs, as in the previous list.

### A diagram

1. `handbook/docs/diagrams/<dNN-name>/model.d2`: the content, nodes and edges. Open the D18 folder as the model: [`d18-quality-flow/`](../diagrams/d18-quality-flow/facts.md).
2. `handbook/docs/diagrams/d18-quality-flow/enterprise.d2:2` (`model`) and the line below it: the site version imports the shared style and the model, and adds the overlays `icons.d2` (`handbook/docs/diagrams/d18-quality-flow/icons.d2:1` (`kafka`)) and `links.d2`. `handbook/docs/diagrams/d18-quality-flow/dark.d2:1` (`dark`) imports the dark style and the model only.
3. `handbook/docs/diagrams/<dNN-name>/enterprise.svg`: the drawing, made by `./build.sh` and committed with the source.
4. `handbook/docs/diagrams/d18-quality-flow/facts.md:5` (`Green`): `facts.md`, a table that gives every node and edge its `file:line` and a quote from the repository. Open [the file](../diagrams/d18-quality-flow/facts.md).
5. `handbook/docs/diagrams/index.md:13` (`D03`): one row in the catalog table. Open [the file](../diagrams/index.md).
6. The page that shows the diagram: an `<object type="image/svg+xml" data="...">` tag, as in [Quality](../architecture/quality.md), so that the links inside the SVG work.

## Steps

The label of each step is in [Status](change-handbook.md#status) and in the [worked example](change-handbook.md#worked-example).

### An own page and its translation { #an-own-page-and-its-translation-1 }

1. Write the page in the section whose language you want, and `git add` the page, its translation and any stub before the build: `handbook/tools/stage.py:140` (`ls-files`) copies only files git tracks, so an untracked page silently drops out of the site (`handbook/README.md:28` (`tools`)). Check: the path matches a pattern of `handbook/languages.toml:9` (`patterns`) or the later ones; a path with no pattern fails the build.
2. Put a label (Implemented, Verified, Measured, Not proven) on each statement about the state of the project, and a source for each number. Check: read [Status labels](../architecture/index.md#status-labels). Not proven: no test reads the labels of own pages. Check it on a copy by deleting a label and running the build.
3. Write links relative. A link to a section of the same page has the file name, `x.md#id`, never `](#id)` (`handbook/README.md:41` (`Правило`)). Check: `make check` runs `tests/unit/test_docs_hygiene.py:218` (`test_relative_links_and_anchors_resolve`) over the tracked pages, and `./build.sh --check` runs the offline link check on both sites.
4. Add the translation next to the page: same heading levels, explicit ids, the same code blocks and link targets. The link goes to the main file, not to the translation. Check, from the repository root: `uv run --no-project --exclude-newer 2026-11-27 --with pytest==9.1.1 --with pyyaml==6.0.3 python -m pytest -p no:cacheprovider handbook/tests/test_translations.py -q` prints `<n> passed`; the test `handbook/tests/test_translations.py:350` (`test_real_pairs_are_consistent`) is the one that reads your pair.
5. Add the nav entry to both configs. Check: `handbook/tests/test_site_configs.py:42` (`test_configs_are_equal_without_language_keys`) and the nav-shape test pass in the same command with `test_site_configs.py`.
6. A page of the guides section has an extra test, `handbook/tests/test_guides.py:277` (`guide_problems`): the fixed set of files (a new guide page needs its name in `handbook/tests/test_guides.py:29` (`GUIDE_NAMES`)), the nine sections of the template and a commit hash that exists. Check: the same pytest command with `test_guides.py`. A page of the data section has its own test, `handbook/tests/test_data_refs.py`: a line of a repo file is named only as `<path>:<N>` followed by an anchor word in brackets, the word standing on that line, never in prose ("line 70"). Check: the same command with `test_data_refs.py`.

### A generated reference page { #a-generated-reference-page-1 }

1. Write the generator function and the call in `generate` (`handbook/tools/gen_reference.py:678` (`generate`)). Read only tracked files, as the other generators do. Check: the function returns a page whose first line is `# <Title>`.
2. Add the stub page, the test and the fixture lines. Check: `python -m pytest handbook/tests/test_gen_reference.py -q` with the command of step 4 above prints `<n> passed`.
3. Add the nav entries. Check: the nav tests as above.
4. Build. Check: `./build.sh --check`; the generated page appears in `site/ru` and `site/en`. The sample `0afa3b3` added one generator (`gen_dbt_docs`) with its stub, tests and nav entry, but to one config only; the pair of configs is Not proven. Check it on a copy by adding a function that lists the files of one folder.

### A diagram { #a-diagram-1 }

1. Draw the model in `model.d2`, the site version in `enterprise.d2`, the dark version in `dark.d2`. Logos and links live only in `icons.d2` and `links.d2`; the dark version and the PNG for posts take neither (`handbook/README.md:47` (`Логотипы`)). Check: `handbook/tests/test_icons.py:151` (`test_valid_tree_has_no_problems`) shows what the tests accept.
2. Use a logo only where the owner of the mark allows it and only from `handbook/docs/diagrams/_icons/`, with its row in `LICENSES.md`. Check: the same test. Not proven: no logo was added after diagram D18. Check it on a copy by naming an icon with no file.
3. Write `facts.md`: a `file:line` and a quote for every node and edge, the aliases of long paths declared in the file, the sections of D18 on gaps and "Render". Check: `handbook/tests/test_facts_refs.py:228` (`test_the_expected_facts_files_exist`) and the reference tests in the same file check only that each file exists and each line is in range (`handbook/tests/test_facts_refs.py:106` (`bad`)); they do not compare the quote with the line, so check quotes by hand with `sed -n 'Np'`.
4. Run `./build.sh` from `handbook/`. It draws `enterprise.svg` and the two PNG files for posts (`handbook/build.sh:80` (`render_diagrams`)). Check: `git status` shows the new SVG; `git add` it, and the `.d2` files and `facts.md` with it.
5. Embed the diagram in the page with the `object` tag and add the row to `diagrams/index.md`. Check: `./build.sh --check`, which compares the size of the `object` with the `viewBox` of the SVG.
6. Run the gate: `cd handbook && ./build.sh --check`. It fails when the SVG is not in git, differs from the one in git (`handbook/build.sh:143` (`check_svg_drift`)) or has no source. Check: the last line `build ok (check, <n> s)`.

## Checks

| Command | Expected last line | What it proves |
|---|---|---|
| `cd handbook && ./build.sh --check` `handbook/README.md:12` (`--check`) | `build ok (check, <n> s)` | both sites build with `--strict`, SVG equal to git, offline links of both sites and inside SVG, typos, and the tests of `handbook/tests/` |
| what `--check` runs in its last step (`handbook/build.sh:165` (`run_tests`)) | the pytest summary `<n> passed` | `test_translations.py`, `test_guides.py`, `test_icons.py`, `test_facts_refs.py`, `test_gen_reference.py` and the others |
| `uv run --no-project --exclude-newer 2026-11-27 --with pytest==9.1.1 --with pyyaml==6.0.3 python -m pytest -p no:cacheprovider handbook/tests/<file> -q` | `<n> passed` | one test file, without a build; run from the repository root, the form `run_tests` uses |

The gate for `handbook/` is `./build.sh --check`. The tests of `handbook/tests/` are not part of `make check` ([handbook README](../../README.md#проверки), `handbook/README.md:51` (`Проверки`)), but `make check` runs the repository hygiene test over the tracked handbook pages (relative links, anchors, long dashes), so run both. A green `make check` alone does not build the site or run the translation, guide and diagram tests. A cold cache needs the network once; the tool versions and checksums are pinned (`handbook/README.md:20` (`Сеть`)). The exact `<n>` of the last line is not recorded, `Not proven`; the format is the `echo` at the end of `handbook/build.sh`.

## What writes data and who approves

- Every step changes files under `handbook/`. `./build.sh` writes `site/` and `.cache/`, which are not committed, redraws the committed `enterprise.svg` of every diagram folder, and keeps its tools in a cache outside the repository (`handbook/build.sh:14` (`cache`)). Nothing writes to the stand, the lake or the source database.
- `./build.sh dbt` is the one command that talks to a service: it reads dbt metadata from a running Trino and writes only to `handbook/.cache/dbt/` (`handbook/README.md:16` (`Trino`)). A page does not need it.
- Approval: the owner of the data platform approves a change that states a new fact about the platform; the two roles are defined in [Change process](change-process.md#what-writes-data-and-who-approves). A logo needs the permission of the owner of the mark; the rules are in `handbook/docs/diagrams/_icons/LICENSES.md`.

## Rollback

1. `git revert` the commit. The SVG, the `.d2` files and `facts.md` go back together.
2. Remove the nav entries of both configs if they were committed in another commit.
3. A generated page needs no data rollback: it is built again on the next build.

Not proven: no revert of a handbook change is recorded. Check it on a copy: revert, run `./build.sh --check`.

## Worked example

Commits that built this handbook, two of them as examples.

Commit `bd8cdc1` made the site build in two languages. `git show --stat bd8cdc1` lists 15 files, among them:

| File | Change | Guide step |
|---|---|---|
| `handbook/docs/architecture/index.ru.md` | new, 35 lines: the translation of an English page | own page, 4 |
| `handbook/docs/index.en.md` | new, 40 lines: the translation of the Russian main page | own page, 4 |
| `handbook/languages.toml` | new, 28 lines: the language of each path | own page, 1 |
| `handbook/zensical.en.toml` and `handbook/zensical.toml` | 191 and 18 lines: a config per language | own page, 5 |
| `handbook/tests/test_translations.py` | new, 413 lines: the pair test | own page, 4 |
| `handbook/tests/test_site_configs.py` | new, 77 lines: configs and nav shape | own page, 5 |
| `handbook/tools/stage.py` | 140 lines: which version of a page goes into which language | own page, 1 and 4 |
| `handbook/README.md` and `handbook/build.sh` | 22 and 56 lines | Checks |

It proves the translation pair, the language patterns, the two configs and the tests that guard them. It does not show a new own page added to the nav: the changes of `handbook/zensical.toml` in it are language keys, not a nav entry. That step is `Not proven`.

Commit `2f783ef` added the diagram D18. `git show --stat 2f783ef` lists 32 files, among them:

| File | Change | Guide step |
|---|---|---|
| `handbook/docs/diagrams/d18-quality-flow/` | `model.d2`, `enterprise.d2`, `dark.d2`, `icons.d2`, `links.d2`, `enterprise.svg`, `facts.md` | diagram, 1 to 4 |
| `handbook/docs/architecture/quality.md` | 12 lines: the heading, the `object` tag, a link to `facts.md` | diagram, 5 |
| `handbook/docs/diagrams/index.md` | 2 lines: the catalog row | diagram, 5 |
| `handbook/docs/diagrams/_icons/` | logos and `LICENSES.md` | diagram, 2 |
| `handbook/tests/test_icons.py` | new, 568 lines | diagram, 1 and 2 |
| `handbook/tools/svg_links.py`, `check_svg_links.py`, `png_source.py` | new tools | diagram, 4 |
| `handbook/build.sh`, `handbook/README.md` | 28 and 6 lines | diagram, 6 |

It proves the diagram steps. It does not prove:

- a generated reference page in full: `0afa3b3` (`git show --stat 0afa3b3`) added one generator, `gen_dbt_docs`, with `handbook/docs/reference/dbt-docs.md` (3 lines), `handbook/tests/test_gen_reference.py` (31 lines) and a nav line in `handbook/zensical.toml` (1 line); it is a partial sample, because the site had one config then. `42ffc0b` created the generator module.
- the nav entry in both configs and the translation of a diagram page: `Not proven`.
- a live run of `./build.sh --check` for this guide: the last line of an earlier run is not recorded in the files this guide reads.

## Status

| Part | Label |
|---|---|
| Files and line anchors | Implemented: the code exists |
| Translation pair, language patterns, diagram files and their tests | Verified: `test_translations.py`, `test_site_configs.py`, `test_icons.py`, `test_facts_refs.py` cover them; `bd8cdc1` and `2f783ef` are the samples |
| Generated reference page | Implemented: the generators and `test_gen_reference.py` exist; `0afa3b3` is a partial sample (one config) |
| `./build.sh --check` last line and duration | Not proven: no recorded output; run it on a copy |
| Nav entry in both configs, rollback | Not proven: no sample, the check is given in the step |

Labels are defined in [Architecture, Status labels](../architecture/index.md#status-labels).
