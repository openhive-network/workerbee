# workerbee under AIDEV

AIDEV verifies changes to this library through the slots in `project.yaml`, integrates
them into `aidev/integration`, and people merge that into `main` through merge
requests. GitLab CI doesn't run for AIDEV branches; see `.gitlab-ci.yml` `workflow:`.

## Suites

`.aidev/run-checks.sh <suite> <step>...` runs the named steps and writes
`test-results/<suite>/junit.xml` (one test case per step, the step's log tail as the
failure body) and, for the Playwright steps, `test-results/<suite>/playwright-junit.xml`
(one case per test).

| Step | What |
|---|---|
| `lint` | ESLint, `--max-warnings=0` (package.json `lint-ci`) |
| `typecheck` | `tsc --noEmit` for `src/`, `packages/blog-logic` and the Playwright tests (`__tests__/tsconfig.json`) |
| `build` | package.json `build` without `prebuild`: tsc, rollup, terser, size-limit; a `dist/` already built from the same inputs is reused |
| `dist-exports` | (after `build`) the files package.json `main`/`types`/`exports` name exist |
| `docs` | the API reference with typedoc, as CI's `generate_docs` |
| `test-mock` | Playwright project `workerbee_testsuite_mock`: 31 tests on recorded API data |
| `test-mock-a`, `-b`, `-c` | the same project split in three by test title (3.x and 6.x; 4.x and 5.x; the rest) |
| `test`, `test-all` | Playwright project `workerbee_testsuite` (89 tests, replayed API recordings), or both projects |
| `test-offline` | the `workerbee_testsuite` tests tagged `@offline` (7): they need no recording either |

| Slot | Steps |
|---|---|
| quick, canary | lint, typecheck, build, test |
| full | concurrent suites: `checks` (lint, typecheck, build, docs, test), `mock_a`, `mock_b`, `mock_c` (build, test-mock-a/b/c) |
| baseline | concurrent suites: `mock_a`, `mock_b`, `mock_c` |
| coverage | build, test-mock |
| static | lint, typecheck |
| system | build, docs |

`test-mock` takes about 6 minutes: it is one file, run serially on a fixed mock port
(8000), as CI's config has it, so neither more workers nor Playwright's `--shard`
can split it. AIDEV's gates give each non-pytest suite about 300 s (ai/aidev#14667),
so `full` and `baseline` run it as three suites of about 2 minutes, split by test
title; `test-mock-c` uses `--grep-invert` of the other two, so a new test always
runs somewhere. Quick and canary (also 300 s) don't run it.

`full`'s and `baseline`'s suites run concurrently (`concurrent: true`), so `full`
takes about as long as its slowest mock suite (~2 minutes) rather than the sum of
all four. That is safe because:

- each suite is its own `--network none` container with its own loopback, so the
  fixed ports (the JSON-RPC mock on 8000, Playwright's `http-server` on 8080, the
  recorded nodes from 28100) never meet. Run on one host's network, they collide;
- they share the checkout, so `pnpm-deps.sh` installs `node_modules` under
  `test-results/.locks/pnpm-deps.lock`, and `build` runs under
  `test-results/.locks/build.lock`: the first suite to reach it builds and writes a
  hash of the build's inputs (`src/`, `packages/blog-logic`, the configs, the lock
  file, Node's version) to `dist/.aidev-build`; the others find that hash and test
  the same `dist/` (`build: reusing dist/ built by suite …` in their log). A failed
  build writes no hash, so every suite builds again and reports the failure itself.
  `__tests__` is not an input, since tests write into it;
- `typecheck` passes `--incremental false`, since the tsconfigs' `incremental`
  would write `dist/.tsbuildinfo` into the `dist/` another suite is rebuilding.

`test` (the `workerbee_testsuite` project, about a minute on 4 workers) needs no
network: the `test` fixture in `__tests__/assets/jest-helper.ts` points the bot at a
local node that replays each test's JSON-RPC calls from
`__tests__/assets/api-recordings/<test file>/<test title>.json.gz`. A test whose calls
aren't recorded fails with a `has no response recorded` error. Record them by running
the tests with network access and `WORKERBEE_TEST_RECORD_FROM=https://api.hive.blog`:
a passing test saves the calls it made beyond its recording (delete the file to record
a test afresh). Tests that make no chain calls, or bring their own local stub node,
carry `{ tag: "@offline" }` and need no recording. There is no coverage tool, so
`coverage` measures nothing yet. The Python package in `python/` (poetry, its own CI
jobs) isn't bound.

## The test runtime image (`runtime/`)

The suites run in a container with `--network none` and your uid. The image is
`runtime/Dockerfile` built on `common-ci-configuration`'s `node-test-tools:develop`
(Node and pnpm at the versions ccc's `docker-bake.hcl` defines; this repository pins
neither), plus a pnpm store filled with `pnpm fetch`, the Chromium build the locked
Playwright needs, and a copy of the `npm-common-config` submodule.
`pnpm-deps.sh` installs `node_modules` offline from the store, and copies the
submodule in when the checkout hasn't initialised it (`.npmrc`, `pnpm-workspace.yaml`
and the tsconfig base are symlinks into it).

AIDEV builds the image itself: `project.yaml` declares `node-test-tools:develop` as a
followed base (`environment.base`, aidev `docs/operations/project-test-runtimes.md`,
"A followed base"). Before a slot runs, AIDEV resolves the tag's current digest and
builds `runtime/Dockerfile` with it as `BASE_IMAGE`, the checkout as the build
context (narrowed by `runtime/Dockerfile.dockerignore` to the files the Dockerfile
copies). It builds again whenever the tag moves or one of `environment.inputs`
changes: `pnpm-lock.yaml`, `package.json`, `packages/blog-logic/package.json`,
`runtime/Dockerfile`, and `.npmrc` and `pnpm-workspace.yaml`, whose submodule commit
it also follows. A lock-file or submodule bump therefore needs no re-pin, and a slot's
runtime line names `built|reused on followed base …node-test-tools:develop@sha256:…`.
`environment.image` is only the seed pin AIDEV reads before a slot is resolved (the
base's digest when the project adopted it); it never has to move. A new input file the Dockerfile copies goes into
`environment.inputs` and `runtime/Dockerfile.dockerignore` together.

The build reads the submodule from the checkout, so the checkout needs it initialised
at the commit HEAD records; a context without it fails the build with
`the build context has no npm-common-config submodule`.

To build the same image locally (it is neither pinned nor pushed):

```bash
git submodule update --init npm-common-config
.aidev/runtime/build.sh   # prints the local tag, workerbee-aidev-runtime:local
```

Run a suite by hand the same way AIDEV does:

```bash
docker run --rm --network none --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v "$PWD":/work -w /work workerbee-aidev-runtime:local .aidev/run-checks.sh quick lint typecheck build test-mock
```
