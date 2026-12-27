# Runbooks

An urgent issue here names one of these runbooks, and no detail, because this repository is public. While it is open, no pull request merges without you. The bot never handles a key, so you do each step yourself.

**To see what was found,** run this on your own computer. It needs `gh`, `jq`, `cargo` and `cargo-audit`, and prints the details only there:

```sh
gh auth login
scripts/clone /tmp/redhaven && FINDINGS=/dev/null scripts/watch /tmp/redhaven
```

**To finish any runbook:**

1. If you dealt with a version or a report that will stay visible, add the name that `scripts/watch` printed to `handled` in `repos.json`. Otherwise the next run opens the issue again.
2. Look at what merged without you since the problem began: `gh pr list --repo redhaven-oss/<name> --state merged --search "author:app/renovate"`, and the same with `author:app/redhaven-maintenance`, whose merges also publish.
3. Close the issue.

## Runbook 1

**crates.io has a version of one of our crates that no Git tag matches.** Someone else may have published it.

1. Look at the version on crates.io: who published it, and when. If it was you, or a release whose last step failed, make the tag, and go to the end.
2. Yank it: `cargo yank redhaven-<crate>@<version>`.
3. At <https://crates.io/settings/tokens>, revoke each token. With trusted publishing there should be none.
4. On the crate's settings page at crates.io, check the owners and the trusted publishers. Remove what you don't know.
5. In each repository, delete the secret `CARGO_REGISTRY_TOKEN` of the environment `release`, if it exists.
6. Look at <https://github.com/settings/security-log> and at the runs of the workflow Release for what you didn't do. If your GitHub account was used, change its password and end its sessions first.
7. Compare the published code with the repository: `cargo download` or `https://crates.io/api/v1/crates/<crate>/<version>/download`.
8. Write to help@crates.io if the version has malicious code, so that they delete it. Then publish a clean version with a higher number, and report it at <https://github.com/RustSec/advisory-db>.

## Runbook 2

**GitHub found a key in a repository.** It is public, so take it as stolen, also if you delete the commit.

1. Open the repository's page Security, then Secret scanning. It says which key it is.
2. Revoke the key where it was made. This table says where.
3. Make a new one, if something still needs it, and put it only where the table says.
4. Look at what the old key did since the commit.
5. Close the alert as revoked.

| Key | Revoke it at | It belongs in |
| --- | --- | --- |
| crates.io token | <https://crates.io/settings/tokens> | nowhere, after trusted publishing is on |
| The bot's App key | <https://github.com/organizations/redhaven-oss/settings/apps>, the App, Private keys | the environment `bot` here |
| Claude sign-in | [the steps of runbook 4](#runbook-4) | the environment `model` here |
| Healthchecks.io address | the check's page, by deleting the check and making a new one | the environment `bot` here |
| GitHub token | <https://github.com/settings/tokens> | nowhere |

## Runbook 3

**A crate or an Action that a job of ours could use in the last 90 days is reported as malicious.** Its code may have run beside a key.

1. Read the report whose number `scripts/watch` printed, at <https://github.com/advisories>. See what it steals, and in which versions.
2. Find the runs that used it: the lock file or the workflow that names it, and the dates of its commits.
3. A build job has no key, so check which jobs ran it. If a job of the environments `release`, `bot` or `model` did, revoke that key as in runbook 2, and look for a release as in runbook 1.
4. If you ran it on your own computer, take each key on that computer as stolen.
5. Remove it: go back to a safe version in the lock file, or pin the Action to a safe commit.
6. If a released crate of ours needs it, yank that version, and publish one without it.

## Runbook 4

**The model's patch held a part of its Claude sign-in.** The patch wasn't used or uploaded, but the model could read what it should not.

1. With a subscription: at <https://claude.ai>, open Settings, then Account. Under "Where you're logged in", find the token, and choose "Log out" in its menu. If it isn't there, look under Settings, Claude Code. If you can't tell which one it is, choose "Log out of all devices" under Account. [Anthropic's help](https://support.claude.com/en/articles/10310342-how-do-i-log-out-of-all-active-sessions) says that this ends the tokens of `claude setup-token` too. Make the new token after that, not before.
2. With the API: in the Claude Console, delete the federation rule. Its tokens end by themselves within an hour.
3. Turn the model off until you know how it happened: delete the secret in the environment `model`. Breaks then wait for you.
4. Look at the usage of the account for what you didn't do.
