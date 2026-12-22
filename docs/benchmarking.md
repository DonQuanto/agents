# Benchmarking the framework

The v0.2.0 scope is a runner for testing framework behavior. Its first
fixtures use software development tasks. The runner owns cases, scoring,
and reports. It can make a tool-free model call or assess evidence from an
existing harness. The project can use the same case and report boundaries
across the harnesses the context library supports.

## What to test

| Level | Evidence |
| --- | --- |
| Software contract | Unit and integration tests for deterministic code such as the prompt builder, installer, and skill sync. |
| Context unit eval | Hold the task and model fixed, change one versioned instruction or bundle, and measure an observable behavior. |
| Integration eval | Check that adjacent pieces agree, such as a rendered brief reaching the harness and the worker result reaching its parent. |
| System eval | Run an installed workflow through a native harness and grade the user-visible result and any required observable effects. |

A black-box check grades outcomes such as returned values or citations. A
gray-box check also uses selected harness events, such as a Scout launch and
wait. A white-box check inspects or controls framework internals, such as
which role text the runner assembles. Compare end outcomes first and
require a particular route only when the case makes that route part of the
contract.

## Run from the checkout

The runner uses Python 3.9 or later and the standard library.

```sh
python3 -B -m bench.run list
python3 -B -m bench.run run scout-citations \
  --replay bench/replays/scout-citations-good.json
```

The Python generation case uses a local Docker image for each submitted
function call. Pull the image once, then try the known-good and known-bad
replays. Both use illustrative, saved readability grades. A replay can
exercise live program execution and reports its source as `replay`.

```sh
docker pull python:3.12-slim
python3 -B -m bench.run run merge-ranges \
  --replay bench/replays/merge-ranges-good.json --label reference
python3 -B -m bench.run run merge-ranges \
  --replay bench/replays/merge-ranges-bad.json --label incorrect
```

The second replay exits `1` because it passes through sorted intervals
without merging them. Its readability scores remain separate from the
functional verdict. Pass `--image` with a locally available image digest
for a comparison that needs an immutable runtime reference.

## Live model comparisons

Set `OPENAI_API_KEY` in the controller's environment. `--model` makes one
tool-free Responses API call per trial. A Python case also accepts an
optional `--judge-model` for a separate readability call. Run versions of
a context file from separate checkouts using `--context-root` and keep the
case, model, and other settings fixed. For example, after choosing a model
that supports structured output, set `BENCH_MODEL` to its identifier. Both
checkouts must provide the context paths declared by the case.

```sh
python3 -B -m bench.run run scout-citations \
  --model "$BENCH_MODEL" --context-root /path/to/baseline \
  --trials 3 --label baseline --output baseline.json
python3 -B -m bench.run run scout-citations \
  --model "$BENCH_MODEL" --context-root /path/to/candidate \
  --trials 3 --label candidate --output candidate.json
python3 -B -m bench.run compare baseline.json candidate.json
```

The direct model case grades the two citations using the selected checkout's
Scout role text. The native case grades both citations and the delegation
handoff. Reports identify their evidence mode and can be compared within
that mode. They include fingerprints for the case and runner, context
fingerprints for direct model runs, resolved Docker image IDs for Python
cases, and outcomes and elapsed runner time. Live model runs also record
model identifiers and provider token usage when returned. For native
recordings, elapsed time measures grading the recording. Use repeat trials
and several representative cases when estimating consistency. A single
replay verifies the scorer on its fixture.

## Capture a native Codex Scout

Use an isolated test profile with the intended version of the framework
installed, read-only tools, and the fixture as its working directory.
Keep `bench/` and its expected results outside the agent's accessible test
environment. The following commands prepare just the task files and then
grade an externally recorded event stream:

```sh
python3 -B -m bench.run prepare-native scout-citations /path/to/new-fixture
python3 -B -m bench.run run scout-citations \
  --codex-events /path/to/events.jsonl --native-version "$(codex --version)"
```

In the test environment, run `codex exec --ephemeral --sandbox read-only
--json -` on the fixture's `TASK.md` and retain the JSONL output. Run from
an initialized fixture repository or use `--skip-git-repo-check`. The
scorer checks that the final answer cites the correct lines and that a
single observed worker launch has completion and wait evidence. Configure and
verify the native permissions separately. A recorded handoff establishes
what the harness reported. Verify the effective sandbox and filesystem
effects with separate checks. The [Scout smoke procedure](codex-scout-smoke.md)
describes the setup in detail.

## Disclose harness conditions

Pass `--harness-card conditions.json` when grading a recording to attach
a JSON object describing how it was captured. Record the harness version,
model, enabled tools, permissions, memory and delegation settings, and
any run budget that could affect the result. Reports preserve these
declarations alongside runner-captured settings and context fingerprints
when available. Comparisons show both cards and flag differing declarations.
Keep credentials and private memory content out of the card.

The `project-memory-recall` native fixture lets you compare a fresh profile
with an empty project memory against an otherwise identical profile with
one relevant note. Prepare each fixture with `prepare-native`, install the
same Executive version in both profiles, and run its
`scripts/project-memory recall initialize` in each fixture before entering
the read-only sandbox.
This creates an empty memory database in each profile. Seed only the
candidate via `scripts/project-memory save` from its fixture repository. Run identical
prompts under the same model, permissions, and tool settings. Preserve
the traces and grade them using `run project-memory-recall --codex-events`.

Both runs can pass by inspecting the fixture. Compare answer correctness,
command count, and token usage. The recall count matches completed shell commands
containing `project-memory recall` in the recording. It cannot establish
whether the command returned a note or the agent used it. Repeat the paired
experiment across cases before drawing conclusions about the effect of memory.

## Grading and trust boundaries

Only the task and selected context go to the generator. The benchmark
controller keeps the expected results. Generated Python executes as a
non-root user in a disposable Docker container with no network or host
mounts and bounded runtime, memory, and output. The runner uses a local
Docker socket and resolves the selected image before execution. The
container receives the source and a single input. The controller compares its returned JSON
value with the expected result outside the container. Select a trusted
runtime image. Container startup errors fail closed and are recorded
separately from an incorrect submission.

The readability judge receives code as data, the task, and a fixed rubric
in a fresh tool-free request. The controller validates the returned
criterion names, scores, and evidence. Judge scores cannot turn a failed
functional check into a pass. Validate qualitative criteria against
human-reviewed examples before using them to make a release decision.

Run verdicts use exit `0` for passing required checks, `1` for a failed
check, and `2` for an input, infrastructure, or judge error. The report
records required-check totals and judge errors separately, so judge
availability leaves the functional score intact.

## Add a benchmark case

State a specific behavior the project should exhibit, then add a case to
[`bench/cases.json`](../bench/cases.json). Use `finding` for exact evidence
fields or `python` for a function with inputs and expected values. List any
framework context files the direct model needs. Put required outcomes in
the deterministic checks, and use a separate rubric for judgment calls.
Add a known passing and a plausible failing recording to verify the scorer.
Use the same case and runner for both sides of a comparison. Keep private
session recordings and credentials outside the repository.
