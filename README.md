# redhaven-maintenance

Keeps the repositories of [redhaven-oss](https://github.com/redhaven-oss) up to date, without their maintainer where that is safe. [`docs/design.md`](docs/design.md) says what it does and why.

- **Each day,** [the workflow Daily](.github/workflows/daily.yml) looks for a new `laravel-rust`, moves each repository to it in the order in which they depend on each other, tests them together, and opens the pull requests. It does the same for a new version of our own crates, such as Tenantry. When our own code fails on one of them, or on an update of Renovate, Claude gets two tries to fix it.
- **Renovate** updates everything else, by [`default.json`](default.json) and [`node.json`](node.json).
- **An issue here** says what needs the maintainer. An urgent one names a [runbook](docs/runbooks.md). The issue "Status of the maintenance" lists what needs nobody.
- **If the daily run stops,** Healthchecks.io writes an email.

These merge by themselves when every check passes, with the repairs that Claude made to our code: a move to a new `laravel-rust`, which also publishes our crates, and new versions of other people's packages, of Rust, of Actions and of database images. So do the copies of `shared/`. The maintainer merges the rest: their own releases, a move to a new version of our own crates alone, a repair of a file that holds rules, and a breaking version of a crate whose types are in our public API.

| Path | What it holds |
| --- | --- |
| [`repos.json`](repos.json) | The repositories, and the files that each one owns, with the reason |
| [`shared/`](shared) | The files that the Rust repositories share. Change one here, and the next daily run opens the pull requests |
| [`scripts/`](scripts) | What the daily run does. The top of each script says how to run it |
| [`docs/graph.md`](docs/graph.md) | What depends on what |

`scripts/check` runs what CI runs.

## Add a repository

1. Add it to `repos.json`, with its kind: `rust` or `node`.
2. Run `scripts/setup-repo <name>` with your own `gh` login. It makes the branch rules and the environment `release`, and turns on the alerts.
3. Give the App and Renovate access to it on GitHub.
4. Run the workflow Daily. It opens the pull request with the shared files, and an issue that lists what else is missing.
5. After its first release, run `scripts/setup` again. It turns on [trusted publishing](https://crates.io/docs/trusted-publishing) for each crate that lacks it, and offers to delete the token that the first release needed.

## Set up this repository

1. Make this repository public. GitHub's free plan protects branches and environments only then.
2. On your own computer, run `scripts/setup`. It makes the branch rules, the environments, the bot's App and the check at Healthchecks.io, saves each key in GitHub, and turns on trusted publishing for each crate. It opens each page that needs a click from you. It is safe to run again, and Enter skips a key that you don't have yet.
3. Turn off paid extra usage in your Claude account, so that a run can't cost money.
4. Turn on notifications for assigned issues in GitHub's app on your phone.

The daily run skips itself until the App exists. When the Claude token is about to end, an issue says so: delete the secret `CLAUDE_CODE_OAUTH_TOKEN` in the environment `model`, and run `scripts/setup` again.

**To pay by API instead of by subscription,** make a federation rule for this repository and the environment `model` in the Claude Console. Put its numbers in the variables `ANTHROPIC_FEDERATION_RULE_ID`, `ANTHROPIC_ORGANIZATION_ID` and `ANTHROPIC_SERVICE_ACCOUNT_ID`, and set the variable `MODEL_AUTH` to `api`.

**To let a pull request loosen a guardrail,** such as one that deletes a test or allows a lint, set the label `loosening-approved` on it. Without the label it can't merge, and the check lists what it loosens. Only you set it. The issue "Status of the maintenance" lists each pull request that has it.

**To stop the merges without you,** open an issue here with the label `urgent`. The next pull requests then wait until you close it.
