# redhaven-maintenance

Keeps the repositories of [redhaven-oss](https://github.com/redhaven-oss) up to date, without their maintainer where that is safe. [`docs/design.md`](docs/design.md) says what it does and why.

- **Each day,** [the workflow Daily](.github/workflows/daily.yml) looks for a new `laravel-rust`, moves each repository to it in the order in which they depend on each other, tests them together, and opens the pull requests. When our own code fails, Claude gets two tries to fix it.
- **Renovate** updates everything else, by [`default.json`](default.json) and [`node.json`](node.json).
- **An issue here** says what needs the maintainer. An urgent one names a [runbook](docs/runbooks.md). The issue "Status of the maintenance" lists what needs nobody.
- **If the daily run stops,** Healthchecks.io writes an email.

The maintainer merges each pull request, except the ones that change only `Cargo.lock` or `rust-toolchain.toml`.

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
5. After its first release, turn on [trusted publishing](https://crates.io/docs/trusted-publishing) for each crate: the repository, the workflow `release.yml`, and the environment `release`. Then delete the token that the first release needed.

## Set up this repository

Do these once, in this order. Nothing here holds a key before step 1 is done, and the daily run skips itself until `APP_CLIENT_ID` exists.

1. **Make this repository public.** GitHub's free plan protects branches and environments only then.
2. **Run `scripts/setup-repo redhaven-maintenance`,** and once for each repository of `repos.json`. It asks before it turns off an older branch rule.
3. **Make the GitHub App** at <https://github.com/organizations/redhaven-oss/settings/apps/new>, without a webhook, for this organization only.
   - Read and write: contents, pull requests, issues, workflows.
   - Read: actions, Dependabot alerts, secret scanning alerts.
   - Install it on this repository and on each one of `repos.json`.
   - Make a private key. Put it in the environment `bot` as the secret `APP_PRIVATE_KEY`, and delete the file. Put the client ID in the repository's variable `APP_CLIENT_ID`.
4. **Make the check** at <https://healthchecks.io>: a period of one day, and a grace time of one day. Put its address in the environment `bot` as the secret `HEALTHCHECKS_URL`.
5. **Give Claude its sign-in,** in the environment `model`. The variable `MODEL_AUTH` chooses which one a run gets.
   - `subscription`, the default: run `claude setup-token`, and save the token as the secret `CLAUDE_CODE_OAUTH_TOKEN`. Put the day on which it ends, a year from now, in the repository's variable `MODEL_TOKEN_ENDS`, such as `2027-12-26`. Turn off paid extra usage in your Claude account, so that a run can't cost money.
   - `api`: in the Claude Console, make a federation rule for this repository and the environment `model`. Put its numbers in the variables `ANTHROPIC_FEDERATION_RULE_ID`, `ANTHROPIC_ORGANIZATION_ID` and `ANTHROPIC_SERVICE_ACCOUNT_ID`.
6. **Install Renovate** from <https://github.com/apps/renovate> on the same repositories.
7. **Turn on trusted publishing** for each crate on crates.io, as in step 5 of "Add a repository". Then delete the old crates.io token, and the secrets `CARGO_REGISTRY_TOKEN`.
8. **Turn on notifications** for assigned issues in GitHub's app on your phone.
9. **Run the workflow Daily.** An issue for each repository lists what is still missing there.

**To let lock files and Rust merge without you,** first see tests 9 to 12 of the design pass. Then add this to `packageRules` in `default.json`:

```json
{
  "matchManagers": ["cargo", "rust-toolchain"],
  "matchUpdateTypes": ["lockFileMaintenance", "minor", "patch"],
  "automerge": true
}
```
