---
name: bash-development
description: Use when writing, debugging, or reviewing Bash scripts, shell entry points, or CI steps that run Bash.
---

# Bash development

Identify how the code runs before editing it. Check its shebang, callers,
CI shell, minimum Bash version, and supported platforms. Preserve command-line
arguments, stdout, stderr, and exit codes that callers depend on. Keep
POSIX shell scripts compatible with their declared interpreter.

## Common decisions

- **How should arguments be passed?** Use an array for a dynamically
  assembled Bash command and execute it with `"${command[@]}"`. Forward
  arguments with `"$@"`. Quote expansions that represent a single value,
  and keep untrusted text out of shell source and `eval`.
- **What happens when a command fails?** Handle expected failures and
  distinguish an empty result from an error. Preserve the project's shell
  options. Trace pipeline and conditional exit statuses before relying on
  `set -e` or adding `pipefail`.
- **Who owns temporary files and changes on disk?** Use a uniquely named
  temporary directory when intermediate files are needed. Register cleanup
  after acquiring it. Check the destination before replacing files, and
  keep cleanup scoped to paths created by the current run.
- **Will it run on the supported platforms?** Check Bash features and
  external command flags against the target environment, especially when
  a script runs on both macOS and Linux.

Run `bash -n` on changed Bash scripts and use the project's ShellCheck
configuration when available. Exercise the real entry point in an isolated
directory when behavior changes. Choose cases that expose the change, such
as paths with spaces, no matches, or a failed dependency. Report which
platforms and failure paths were exercised.

## Personal preferences

When this skill applies, read
`$XDG_CONFIG_HOME/agents/skill-preferences/bash-development.md` if it
exists. Use `~/.config` as the config root if `XDG_CONFIG_HOME` is unset,
empty, or relative. If the file is absent, use this skill's defaults.

Apply preferences to choices the task and project leave open, such as
function naming or preferred checks for new scripts. Follow the current
request and established project requirements.

### Learn preferences

Save explicit cross-project Bash preferences to the file above within
the applicable write permissions. If repeated corrections suggest a
preference, propose the exact wording and wait for confirmation. Keep
task-specific directions and project conventions at their original scope.

Read existing entries before saving. Update matching entries, retain any
conditions or exceptions, and preserve unrelated preferences. Ask the user if you can save a preference for them.
