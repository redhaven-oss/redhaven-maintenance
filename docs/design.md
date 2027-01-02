# Design of redhaven-maintenance

Status: built. The central run has worked each day since 27 December 2026. Facts about the repositories were checked on 23 December 2026, before that.

This repository keeps the Red Haven repositories up to date. Scripts find the work and decide what is acceptable. A model is called only to fix code that a script can't. The maintainer is contacted only when something needs a person.

Two limits come before everything below:

- The system never rotates a key. It publishes a crate without the maintainer only to move it to a new framework.
- If the system needs regular maintenance itself, the design has failed.

## Words

- **Maintainer:** the person who owns the Red Haven repositories.
- **Bot:** the scripts and workflows of this repository, and the GitHub App they act as.
- **Model:** Claude Code, in one job of this repository.
- **Framework:** Laravel for Rust, the crates `laravel-rust` and `laravel-rust-database`.
- **Central run:** the daily workflow of this repository.
- **Unattended merge:** a pull request that merges with no approval from a person.

## How it fits together

```text
                    this repository (public)
  daily:  central run ──► read repos, crates.io ──► issues, pull requests ──► check in with the outside monitor
                │
                ├─ new framework release, or a new crate of ours ─► upgrade each repo in graph order
                │                              └─ our code fails twice ─► model ─► patch check ─► pull request
                └─ else, framework branch moved ─► canary (recorded only)

  Renovate (hosted by Mend) ──► pull requests for other crates, Actions, images, Rust, lock files
  each repository's own CI  ──► tests, shared-file check, age check ──► branch rules ──► merges by itself
  merge with a new version  ──► that repository's release workflow ──► crates.io
```

There is no database. State lives in GitHub: pull requests, issues, and one pinned status issue here.

## The repositories

| Repository | Kind | What it gets |
| --- | --- | --- |
| tenantry, sourcery, conveyance, tenant-adapters, secret-loader | `rust` | Everything below |
| evidence-kit | `node` | Renovate, branch rules, security alerts, the daily watch |
| marketing-site | none | Left out, because it isn't a released package |

`repos.json` lists them. It is the only hand-written list of repositories. For each one it holds the name, the kind, and the files that the repository owns, each with a one-line reason.

## Decisions

### 1. Scope

**Decision.** Upgrades of the framework and other dependencies, up to the maintainer's approval, and enforced prevention of drift. The five Rust repositories are in from the start.

**Why.** Copied scripts had already drifted. Three repositories still counted a mutant's timeout as caught after the others were fixed.

**Rejected.** Upgrades alone, which leaves drift to grow. Reports of drift without a check, which prevent nothing.

### 2. Routine updates: Renovate, hosted by Mend

**Decision.** Renovate's free hosted app updates third-party crates (Spatie's included), npm packages of the showcases, GitHub Actions, database images, Rust, and lock files. Our own script updates the framework, every `redhaven-*` crate, and the `tracing` and OpenTelemetry crates that the framework uses, in the manifests and the READMEs. Renovate ignores those. Neither touches a version that starts with `=`.

**Why.** A test run found every nested crate. Our own crates need an order across repositories that Renovate doesn't know.

**Rejected.** Dependabot, which needs a full configuration in each repository. Renovate run by ourselves, which is one more thing to keep alive. It is the fallback if Mend's free plan ends, with the same rules.

**Cost.** Mend's app can write to each repository. The branch rules limit what it can merge.

**Settings that a test proved necessary:**

```json
{
  "extends": ["config:recommended"],
  "ignorePresets": [":ignoreModulesAndTests"],
  "packageRules": [
    { "matchManagers": ["cargo"], "matchCurrentValue": "/^=/", "enabled": false }
  ]
}
```

Without `ignorePresets`, Renovate skips `examples/`. `"ignorePaths": []` doesn't fix that. Without the rule, it raised `=0.1.7` to `=0.1.8`.

**Lock files** change twice a week, on Monday and Thursday. Renovate raises a package that no manifest names only there, also when it has a known fault, so this brings such a fix without anyone's help.

**This changed on 2 January 2027.** It was once a week, and its first Monday brought nothing. Our own script had moved each repository to laravel-rust 0.7.0 the day before. Cargo then finds no version that is 3 days old, and updates nothing. Renovate says so only in its log. Two days that are 3 days apart can't both fail because of one release, and the watch list of decision 12 finds a repository without such an update.

**The oldest MySQL** of tenantry's tests stays at 8.4, by a rule in `default.json`. Its tests also run on the newest MySQL, which Renovate raises. Each version is there for its own users: MySQL 9.6 moved the function `SHA1` out of the server, and Tenantry 0.17.1 failed from there on.

### 3. Dependency graph

**Decision.** A script builds it from `cargo metadata --no-deps` for each `Cargo.toml`, on every run. A copy without versions is committed for people to read. The bot never reads that copy.

**Why.** The manifests are already the truth. The spike took 3 seconds and found 218 links, of which 89 matter.

**Rejected.** A hand-written graph, which goes out of date. A policy file of exceptions: the only exceptions today are `=` pins, which Cargo already expresses. If one appears that Cargo can't express, add a policy file that fails when it names a package that doesn't exist.

**Rule.** If a listed repository is missing or Cargo can't read a manifest, the run stops and says why.

### 4. Canary

**Decision.** One canary, in the central run. If there is a new framework release, the run starts an upgrade. Otherwise, if the framework's `0.x` branch changed since the last run, it runs the canary: the same code as an upgrade, with the branch as its target. The `scripts/canary` and `canary.yml` of each repository are deleted.

**Why.** The weekly canaries missed 0.5.0, whose last break landed four hours after they ran. They also stop at a missing patch when the branch has a newer version than the manifest.

**Rejected.** A canary in each repository, fixed five times. No canary.

**Rule.** A failure is recorded only. It contacts nobody and never calls the model.

### 5. Shared files

**Decision.** Master copies live in `shared/`. Each repository gets complete files, with its own name filled in, and `.github/shared.sha256`, a checksum of each one. It also gets `.github/owned`, the names of the files that it owns. `scripts/check` compares them, with no network and no token. The central run also compares each repository with the master, and opens a pull request, which merges by decision 8.

**The rule for drift.** If copies differ only by the repository's name, the file is shared. Otherwise the repository owns its copy, with a one-line reason in `repos.json`. A script, workflow or tool configuration on neither list fails `scripts/check` of its repository, and the central run reports it.

**Renovate and the shared files.** Renovate raises the versions in `shared/`, and the central run copies them to each repository. There, `ignorePaths` in `renovate.json` names each shared file, and `scripts/sync` writes that list. An update of Renovate that changes a shared file all the same can't pass and gets no repair, so the status issue names it.

**This changed on 2 January 2027.** Renovate first raised the Actions of the copies too. Those pull requests failed `scripts/shared-files`, and the model tried each one twice for nothing.

| File | Shared by |
| --- | --- |
| `.claude/settings.json`, `scripts/rules-changed`, `scripts/loosened`, `scripts/tag-release`, `.claude/hooks/check-before-stop` | all five |
| `scripts/readme-names` | all five. It fails when a README never names a public function, attribute, or derive of its crate. Each `scripts/check` runs it after `cargo doc`, whose list it reads. It leaves out types, traits, methods, and macros, because a README often has no reason to name one |
| `scripts/workflow-limits` | all five. It fails when a job has no time limit, or a workflow names no permissions. Each `scripts/check` runs it, and the one here too |
| `scripts/semver`, `scripts/mutants-in-diff`, `mutants.yml`, `.cargo/mutants.toml`, `.config/nextest.toml` | each repository whose copy already matches, two to four of them |
| `scripts/publish`, `release.yml` | sourcery, conveyance, secret-loader |
| `readme/tests/examples.rs` | each repository with the crate `readme/`. Elsewhere Cargo would publish the file with the crate around it, so `scripts/sync` leaves it out. It also checks that each README names the framework's version in `Cargo.lock`, in the words that `scripts/upgrade` updates |
| `tests/architecture/shape.rs` | all five. The rules of the modules, the surfaces, the comments and the docs of a library, as functions. The `tests/architecture.rs` of each package names its libraries, and has a test for each rule. Clippy fails when it leaves one out, because the function is then unused |
| `tests/architecture/model.rs` | the four with a model of `src/`. The rules that keep a Stateright model beside its code, in the same way |
| `scripts/check`, `clippy.toml`, `tests.yml`, `oracle.yml` | nobody: each repository owns its own |

**Rejected.** Reusable workflows, because `scripts/check` and the agent's hook need the files on disk. Shared files with settings, because they are harder to read than copies.

**Cost.** A shared file can't be fixed in one repository. The change starts here.

### 6. Framework upgrades

**Decision.** The bot upgrades all five repositories together, and the merges go in order. Tenantry's pull request opens ready. The ones that test with Tenantry open as drafts, already tested against the upgraded Tenantry. After Tenantry's release, the bot updates the drafts and marks them ready. Each one that is ready merges by itself when its checks pass, by decision 8, and that publishes it.

**Which versions a crate accepts.** Only the newest line, such as 0.6.

- A new line, such as 0.6 after 0.5: each crate that uses the framework asks for it, as a breaking release.
- A patch release, such as 0.5.1: only the lock files change, and no crate is released.

**This changed in Phase 4.** The first decision was to accept both lines, as a patch release, when the same code passes on both. A test showed that this breaks applications. One on 0.4 that adds a crate which accepts 0.4 and 0.5 gets both frameworks in its lock file, also after `cargo update`, and the build fails until its owner runs `cargo update laravel-rust@0.5.0 --precise 0.4.0`. The adapters document that step today.

**Waiting for Spatie.** Its version ranges accept any framework below 1.0, so only a build shows whether a crate works. Cargo names the crate that failed.

- An outside crate failed: retry daily, don't call the model, and open an issue after 7 days.
- Our crate failed: decision 7 applies.

The five adapters share a lock file, so they move together.

**Our own crates.** The run also looks for a newer version of each crate of ours that another repository uses, such as Tenantry, and moves that repository in a pull request of its own. It changes the manifests, the READMEs and the lock files, and no crate is released. A repository has one move at a time, and the framework comes first, because its move takes our crates along. The maintainer merges these, because decision 8 names only the move to a new framework.

**This changed on 2 January 2027.** Our crates moved only together with the framework. Tenantry 0.17.2 works on MySQL 26.10, and the four repositories that test with Tenantry stayed on 0.16 and 0.17.0, so their tests failed there.

**`=` pins.** If one blocks an upgrade, the bot opens an issue and stops there.

**Changes that compile.** 0.5.0 can apply a write twice after a lost connection, and no build shows that. A script copies the framework's "Behavioral changes" notes for the version into each upgrade pull request.

**Rejected.** Starting each repository only after Tenantry's release, which finds problems late. Pointing the others at Tenantry's Git repository, which tests code that nobody can install.

### 7. The model

**Decision.** Claude Code runs in GitHub Actions here. It produces a patch and nothing else.

| | |
| --- | --- |
| **Trigger** | Our own package fails to build, lint or test on a new framework, on a new crate of ours, or in a pull request of Renovate, and fails again on a rerun. Or only the CI of that pull request fails, such as its job for semver |
| **Never for** | Canary failures, outside crates, drift, evidence-kit |
| **Limits** | Two tries for each repository and release, or for each change of Renovate. Each has 60 minutes, and a limit of turns (subscription) or $5 (API) |
| **Reads** | The repository, the error, the framework's upgrade notes for that version |
| **Never reads** | Issues, comments, the web |
| **Sign-in** | The variable `MODEL_AUTH`: `subscription` (default) or `api`. A run gets only the one that is chosen |

If the subscription's allowance runs out, the try doesn't count, and the bot tries again the next day. It never changes to the API by itself, because that could cost money. After two failed tries, an issue shows what was tried.

**Where the patch goes.** For the framework and our own crates, into the bot's own pull request. For an update of Renovate, onto Renovate's own branch, so the pull request then merges by the rules of decision 8.

**What only CI runs.** The daily run knows `scripts/check` and no other job, because each repository has its own. When `scripts/check` passes and the CI of the pull request fails, the model gets the end of each failed job's log. CI judges its patch after the push.

**This changed after Phase 4.** The first decision was to repair only the framework and Rust. In the first week, several updates of Renovate broke our code, and each waited for the maintainer.

**Rejected.** Claude cloud sessions, which push as the maintainer, so their work can't be told apart. No model, which needs the maintainer for each break.

**Cost.** The subscription's token lasts a year and must be renewed by hand. It shares the maintainer's own allowance.

### 8. Trust

**Decision.** A pull request merges unattended when it changes only the versions of other people's packages, or of Rust, and only in the Rust repositories. It needs every check to pass and 3 days of age. The `age` check, `scripts/lock-age`, reads `Cargo.toml`, `Cargo.lock`, `package.json`, `package-lock.json` and `rust-toolchain.toml`, and fails when anything else in them changes.

Two more kinds merge on the same terms. The bot's move to a new framework may change the framework's versions and raise our own, which publishes our crates. Renovate may change Spatie's versions, the versions of Docker's official images in a `compose.yaml`, and a version that fixes a known fault, which doesn't wait 3 days. Its updates of the lock files may also raise our own crates, once they are 3 days old. The manifests still name which versions fit.

A pull request of the bot or of Renovate may also hold the model's repair of our code. It merges unattended when the patch check passes, unless it changes a file that `CODEOWNERS` lists by path. Those hold rules, so they wait for the maintainer.

These still need the maintainer: a release that isn't for a new framework, a changed `=` pin, and a breaking version of a crate whose types are in our public API. `scripts/lock-age` finds those: it builds the documentation of each crate that we publish as JSON, and lists the crates that its public items name.

**This changed after Phase 4.** The first decision was lock files and Rust only. The first day showed that this left most of Renovate's pull requests to the maintainer, one line each. The first week showed the same for repairs and for breaking versions that no user sees. The first framework release showed it for the framework: five pull requests that passed everything, and each waited for the maintainer. They then dropped the rule that nothing publishes without them, for maintenance.

**This changed on 2 January 2027.** Our own crates in a lock file needed the maintainer, whatever their age. One new version of ours would then have held back each update of the lock files, with the fixes of known faults in it.

**Files with an owner.** `age` runs from the pull request itself, so it can't judge a change of the checks or the workflows. `scripts/merge` in the daily run does, from here. It merges the bot's copies of `shared/` when they are what `shared/` holds, and Renovate's updates that change only versions. An Action's new commit has to be the one of its tag. For this, the bot can bypass the second rule below, in a pull request. It can't bypass the first.

**Branch rules,** two in each repository:

1. Each change is a pull request and passes all checks. Nobody can bypass this, the maintainer included.
2. A code owner approves it. The maintainer can bypass this one in a pull request, because GitHub doesn't let authors approve their own. So can the bot.

`CODEOWNERS` starts with `*`, which gives each file an owner. Then `*.rs` and `*.md` take it from code and documents, the lines with a path give it back to the files that hold rules, and the last lines take it from the five files of versions. What has no owner, `age` decides.

**One required job.** The branch rules ask for the job `passed`, which needs each other job of the tests, and for `age`. So a new job needs no change of a branch rule.

**The patch check.** The script `scripts/patch-check`, which has an owner, so the model can't change it unseen. The daily run uses it before it offers a patch, and `age` again in the pull request. It rejects a patch that:

- changes anything but Rust and Markdown files
- adds `allow`, `expect`, `ignore`, or a skip of mutation tests
- makes an existing test disappear

The model may edit other tests, because Tenantry's move to framework 0.4 needed that. These rules would have accepted that move: no test disappeared, and nothing was silenced. The text of a framework's pull request lists such edits first.

**A guardrail doesn't get weaker unseen.** `scripts/loosened` runs in `age` on each pull request of a person or an agent, and in `passed` here, because most guardrails of the Rust repositories start in `shared/`. It fails when a lint is allowed or lowered, a test is gone, ignored or has fewer assertions, a ban or an owner is gone, a check no longer runs, or a timeout grows. The maintainer sets the label `loosening-approved` to let one through, and the status issue lists each pull request that has it. The version of the main branch judges, so a pull request can't change its own judge.

It is less strict than the patch check in two ways. New code may have a `cfg`, and a new test an `ignore`, because neither makes an existing check weaker. And a change that adds a ban to `clippy.toml` may `expect` the lint of that kind of ban, because a ban with exemptions is stricter than none. So an exemption that has nothing to do with the new ban can pass beside it. It can't see a weaker rule in the code of `tests/architecture.rs`, of a model or of a script, or a longer wait in a test. For those, `scripts/rules-changed` still warns about each file that holds rules. GitHub can't tell the maintainer from an agent that acts as them, so an agent could set the label. The list in the status issue shows that.

**The cost of unattended repairs.** Code that Claude wrote can be on crates.io before anyone reads it. A version there can be yanked, but never replaced. What no test covers, users can find first.

**The bot and `AGENTS.md`.** Those files let agents that work at the maintainer's request merge and release their own pull requests. That permission doesn't cover the bot, and doesn't let an agent approve the bot's pull requests. GitHub can't enforce the second part, because agents act as the maintainer. Each `AGENTS.md` says it.

**Rejected.** No unattended merges, so routine updates pile up. Everything that passes, which would include any change of a workflow that runs with keys.

**Cost.** If a check breaks, nothing merges until it is fixed or the rule is turned off.

### 9. Releases

**Decision.** The pull request includes the new version, and merging it publishes. For a move to a new framework it needs no person, by decision 8. Any other release is the maintainer's to merge. Every Rust repository works this way, Sourcery included.

- **Version:** a script chooses it, by the rule in decision 6 and `cargo-semver-checks`.
- **Pull request, in this order:** the crates and versions it publishes, test edits by the model, behavioral changes, check results.
- **Changelog:** an entry where the repository has one.

**Rejected.** release-plz, which reads versions from a commit format that the repositories don't use. A second approval after the merge, which would also stop the maintainer's own agents.

**Cost.** crates.io can yank a version, but never replace it.

### 10. Security

| Identity | Access |
| --- | --- |
| **Model job** | Its Claude sign-in. No GitHub write token. Tools: read, edit, search, and one check command |
| **Build code in the model job** | None. It runs as another system user with an empty environment |
| **Bot's GitHub App** | Contents, pull requests, workflows and issues: write. Tokens last an hour and name one repository. No administration. It can bypass the rule that asks for the owner's approval, in a pull request, and no other rule |
| **The same App, to look** | A token that only reads, for all repositories: also workflow runs, secret scanning alerts and Dependabot alerts |
| **Release: check job** | None |
| **Release: publish job** | A crates.io token of 30 minutes, from trusted publishing, in the environment `release` |

- **Publishing builds nothing.** The publish job uses `--no-verify`, because the check job already built the package. A build script therefore never runs beside the token.
- **Age.** New third-party versions wait 3 days. Cargo enforces this for each package of a lock file from Rust 1.100. Rust 1.99 ignored it in a test. The `age` check in CI is what protects unattended merges.
- **Exceptions to the age.** Security fixes, the framework and Spatie don't wait.
- **Actions** are pinned to full commits. Their updates come in one pull request a month for each repository, and merge by themselves when they change only versions.
- **Untrusted text.** Upgrade notes reach the model as data, and pull requests as quoted text. The worst result is a bad patch, which still meets the patch check and every test.

**Rejected.** A wait of 7 days: Cargo refuses the whole update while a required version is too new, and the framework releases about weekly.

### 11. Contacting the maintainer

**Decision.** GitHub is the channel. Fixed rules choose the level.

| Level | Events |
| --- | --- |
| **Urgent:** an issue here, assigned to the maintainer, which GitHub's app pushes to a phone | A key may be stolen. Malicious code is in use |
| **Normal:** an issue or pull request | A pull request that passed waits for the maintainer for 7 days. The model gave up. A release failed. Spatie is stuck for 7 days. An `=` pin blocks an upgrade. A crate we ship has a high or critical vulnerability with no compatible fix. The Claude token ends within 30 days. Anything from the watch list in decision 12 |
| **Recorded:** the status issue | Canary failures, vulnerabilities with a lower rating or none and no compatible fix, unmaintained crates, failed third-party updates, an allowance that ran out, pull requests with the label `loosening-approved` |

Each problem has one issue, which closes itself when the problem is gone. An urgent one never closes itself. It gets a comment each day until the maintainer closes it.

**What means "rotate a key":**

- crates.io has a version of one of our crates that no Git tag matches, after two hours
- GitHub finds one of our keys in a repository
- a crate or Action that a job of ours used is reported as malicious

While an urgent issue is open, the `age` check fails everywhere, so nothing merges unattended.

**An urgent issue says little,** because this repository is public: "Urgent: follow runbook 2". The details aren't in the logs either. The maintainer sees them by running `scripts/watch` on their own computer. What stays visible after the runbook, such as a yanked version, goes in `handled` in `repos.json`. The runbook covers how to revoke each key, replace it, and look for damage. The bot never handles a key.

**Rejected.** A second service for pushes, such as ntfy. Messages for unmaintained crates: a scan found 13 advisories, and 7 were only that.

### 12. Silent failure

**Decision.** The last step of the central run checks in with Healthchecks.io. If no check-in arrives for a day, plus a day of grace, it sends an email. This is the only exception to decision 11, because GitHub can't report its own failure.

**The watch list.** Before it checks in, the central run opens an issue if:

- a scheduled workflow is disabled or overdue, which GitHub does in public repositories after 60 days without activity
- a scheduled test run failed
- Renovate updated no lock file of a Rust repository for 14 days
- a repository can't be read, or crates.io doesn't have the version on `main`
- evidence-kit has had unreleased changes for 30 days
- the agents of a repository don't load the section "Pull requests and releases", which `scripts/permission-check` looks for. The bot's work there goes on
- a rule of a repository isn't the one that `scripts/setup-repo` makes, which `scripts/setup-repo --check` compares. The bot's work there goes on. GitHub hides who can bypass a rule from the App, because the App can't change rules. So only the maintainer's login compares the bypasses
- `cargo test` of a Rust repository doesn't run the crate `readme/`, which compiles the Rust examples of its READMEs
- `scripts/check` of a Rust repository doesn't run `scripts/readme-names` or `scripts/workflow-limits`
- a file of `scripts/` of a Rust repository has a `curl` or a `docker` command that downloads without a retry. One bad answer of a server then fails a job, as one of Docker Hub did in secret-loader

The status issue lists each item of Rust code, of ten lines or more, that three or more repositories hold word for word. `scripts/copied` finds them. It says where a file of `shared/` would take the place of copies, and nobody has to act on it.

**The daily look.** An agent runs `scripts/attention` once a day, after the central run, with the maintainer's login. It acts only on a line that is new since the last day. The script lists the open issues here, and what the central run doesn't see:

- a security problem that someone reported to us in private
- each Dependabot alert, also of an npm package. `cargo audit` knows only crates
- an issue or a pull request of someone else, and a pull request that is open for more than 3 days
- a workflow whose last run on `main` failed, such as a release
- the same for marketing-site, which isn't in `repos.json`

A list that it can't read is a line too. It refuses to run in a workflow, because a private report must not reach a public log.

**Rejected.** A second repository that watches this one, which can stop for the same reason. A regular "all is well" message, whose absence nobody notices.

### 13. Adding a repository

**Decision.** One entry in `repos.json`, a setup script, and a check that names what is missing. Until the check passes, the bot does nothing else there.

1. Add the entry.
2. The maintainer runs `scripts/setup-repo` with their own login. It makes the branch rules, the `release` environment, and the security alerts.
3. The bot opens one pull request with the shared files, the `CODEOWNERS` lines, and the Renovate file.
4. The maintainer gives the App and Renovate access.
5. After the first release, the maintainer turns on trusted publishing. The first release needs a temporary crates.io token.

The current repositories join the same way, secret-loader first.

**evidence-kit.** Renovate also updates the commit of `open-capture` in `lib/opencapture.mjs` and the workflows in `templates/`. Its tests run on each pull request. `scripts/merge` merges what changes only versions. Its README installs from `main`, so users get that at once.

**Rejected.** A written checklist. A template repository, which is one more copy that drifts.

### 14. Name and visibility

**Decision.** The name stays. The repository becomes public before it holds a key.

**Why.** On GitHub's free plan, only a public repository has branch rules and protected environments. Its Actions minutes are free too.

**Cost.** The design, the logs and the issues are public, and copies can't be recalled. So the design must be safe for someone who has read it. No workflow with a key runs for a pull request from outside, and a check here enforces that. Debug logging stays off, because it shows the model's full output.

**Rejected.** Private on the free plan, with keys that nothing protects. Private on the paid Team plan, which also works.

### 15. The version of Rust

**Decision.** Each Rust repository pins Rust in `rust-toolchain.toml`. Renovate raises it, with the merge rule of decision 8. If our code fails on the new version, decision 7 applies, as for each update of Renovate.

**Why.** CI used the latest Rust and fails on warnings, so a new Rust could stop every pull request at once. On the 1.101 beta, Sourcery failed a new lint. On the 1.102 beta, some tests of Tenantry and Sourcery didn't compile.

**Rejected.** The latest Rust. Warnings that don't fail, which loosens a rule and wouldn't have caught the second problem.

**Cost.** Users can have a new Rust a few days before our CI does.

## What each action may and may not do

| Action | May | May not |
| --- | --- | --- |
| **Central run** | Read repositories, crates.io and advisories. Open and close issues. Start the jobs below | Change code. Merge. Publish |
| **Canary** | Build and test copies | Open an issue. Call the model |
| **Upgrade** | Change versions, lock files and changelogs on a branch. Open and update its own pull requests. Add a repair to one of Renovate | Change an `=` pin. Merge |
| **Model** | Edit a copy of one repository, and run the check command | Reach GitHub, the web, or a key other than its own sign-in |
| **Patch check** | Reject a patch, or pass it to a pull request | Change a patch so that it passes |
| **Sync of shared files** | Open a pull request in a repository | Merge it. Change a file that the repository owns |
| **Renovate** | Open pull requests. Merge the ones that decision 8 allows, with their repairs | Touch the framework, its `tracing` and OpenTelemetry crates, `redhaven-*` or `=` pins. Merge anything in evidence-kit |
| **Release workflow** | Publish the version on `main`, and tag it | Choose a version. Run build code beside the token |
| **`scripts/setup-repo`** | Change settings, with the maintainer's login, when the maintainer runs it | Run in a workflow, except with `--check`, which changes nothing |

## Failure modes

| What goes wrong | What happens |
| --- | --- |
| The central run stops, or GitHub is down | No check-in, so an email within about two days |
| Healthchecks.io is down or gone | The system goes on without a monitor. Its monthly report stops arriving |
| A new framework breaks everything | Two tries for each package, then one issue with what was tried |
| Tenantry is released, and a draft then fails | The draft stays a draft. Decision 7 applies |
| A release stops halfway | The central run sees that crates.io lacks the version, and opens an issue. A rerun publishes only what is missing |
| A bad version is published | The maintainer yanks it and releases a fix. The system does neither |
| A bad dependency version appears | It waits 3 days. If it is reported as malicious after we used it, that is urgent |
| A third-party version is too new for Cargo | The whole lock file update waits for the next run |
| Upgrade notes try to steer the model | It has no key to GitHub and no web. The patch check and the tests remain |
| The model weakens an ordinary test | The checks don't catch this. The pull request names each file, and a release can go out before anyone looks |
| Someone edits a shared file and its checksum | The central run compares with the master, and opens a pull request |
| A shared file has a bug | It reaches each repository by pull request, and each one's CI runs first |
| Mend ends its free plan | Renovate goes quiet, and an issue opens after 14 days. We run it ourselves, with the same rules |
| The Claude token ends | An issue opens 30 days before. After that, breaks wait for the maintainer |
| The App's key is stolen | It can open pull requests and push branches. Code on a branch of Renovate or of the bot can then reach `main` and crates.io, if it passes every check. So can a file of rules, because the bot bypasses the owner's approval. Runbook |
| A lock file merges just as an urgent issue opens | Possible, because its check already passed. The runbook includes a look at the last merges |

## Acceptance tests

Each one runs once in Phase 4, and its result goes into the pull request that adds the feature. Tests that need a failure use a branch or a throwaway repository, never a published crate.

**Graph and upgrades**

1. The graph of the five repositories puts Tenantry before the crates that test with it. A `Cargo.toml` that can't be read stops the run with its path.
2. From commits that used framework 0.4, an upgrade to 0.5 gives five results in order, with no `=` pin changed.
3. A build where an outside crate fails is recorded as waiting. A build where ours fails calls the model, after one rerun.
4. An upgrade pull request contains the "Behavioral changes" of its version.

**Model and trust**

5. A process of the build user can't read the model's sign-in from the environment, `/proc`, or a file.
6. With `MODEL_AUTH=subscription`, the job has no API credential, and the other way round.
7. A try stops at its limit. After two, there is one issue and no third try.
8. The patch check rejects each of these: a change to `scripts/check`, a new `#[allow]`, a new `#[ignore]`, a deleted test, a renamed test. It accepts the real edits of Tenantry's move to 0.4 (commit `2985637`), without its version changes, which a script makes.

**Merging**

9. A pull request that changes only versions, as decision 8 allows, merges with no approval. One that also changes another file doesn't.
10. A pull request with a failing check can't merge, for the maintainer either.
11. The `age` check fails for a lock file with a version from today, and passes for one with versions older than 3 days.
12. While an urgent issue is open, the `age` check fails in each repository.

**Shared files**

13. An edited shared file fails `scripts/check`, and the message says to change it here. An edit of both the file and its checksum opens a sync pull request.
14. A new script that nothing declares is reported.

**Releases and keys**

15. `scripts/publish --dry-run` passes in each repository. The publish job has the token, and the check job doesn't.
16. A crate with trusted publishing publishes its next real release without a stored token.
17. A made-up version with no tag, in test data, opens an urgent issue that names only a runbook.

**Contact and silence**

18. An urgent issue reaches the maintainer's phone.
19. With the central run turned off, the email arrives within two days.
20. A disabled scheduled workflow opens an issue.

**Joining**

21. secret-loader joins with the steps of decision 13 alone. Any extra step becomes part of the script or the check.
22. In evidence-kit, Renovate opens a pull request for `open-capture`, for a workflow in `templates/`, and for its own workflow.
23. A check here fails for a workflow that uses `pull_request_target`, or that gives a key to a job which an outside pull request can start.

Unattended merges stay off until tests 9 to 12 pass.

## Build order

1. The maintainer makes this repository public. Then the maintainer creates the App, the protected environments, the Claude token, and the Healthchecks.io check.
2. `repos.json`, the graph, and the check of what is missing.
3. Shared files, the `age` check, and `scripts/setup-repo`.
4. secret-loader joins, then conveyance, tenant-adapters, sourcery and tenantry, then evidence-kit.
5. The central run, with its issues, watch list and check-in.
6. Upgrades and the canary. Then the canaries of the repositories are deleted.
7. The model and the patch check.
8. Trusted publishing for each crate. Then the old crates.io token is deleted.
9. Unattended merges are turned on.

**Clean-up, as each repository joins:**

- Conveyance, tenant-adapters, secret-loader: a mutant that times out isn't caught. Check first, because newer commits may have fixed it.
- Sourcery: publish on merge, and add the `*` line to `CODEOWNERS`. **The merge that changes this publishes Sourcery for the first time,** so the maintainer merges it.
- Conveyance, secret-loader: publish from the environment `release`.
- Tenantry: tag each release of `redhaven-tenant-contract`.
- Tenantry, Sourcery: `CONTRIBUTING.md` describes releases by tag.
- All: `CONTRIBUTING.md` describes the canary, and some say that GitHub enforces nothing.

**The maintainer merges** each pull request that publishes a version for another reason than a new framework, changes a branch rule, or changes a file that holds rules by more than a version.

## Details to review

These came up while writing. They weren't discussed as decisions.

- **The limit of turns is 100** for each try with the subscription, until a real run shows a better number.
- **An open urgent issue stops unattended merges** by failing the `age` check, because GitHub does those merges, not the bot.
- **Drafts stay red** until Tenantry is released, because their CI can't get a version that isn't published. The central run's own results are in the pull request.

## Results of the acceptance tests

| Test | Result |
| --- | --- |
| 1 Graph | Pass. The order is tenantry, tenant-adapters, sourcery, secret-loader, conveyance, and a broken `Cargo.toml` stops the run with its path |
| 2 Upgrade from 0.4 to 0.5 | Pass for all five Rust repositories, from their last commits before 0.5, each against the unreleased crates of the ones before it. Tenantry's `Cargo.toml` came out the same as the one made by hand |
| 3 Outside or ours | Pass, in `tests/run`. In Tenantry's move to 0.4, whose tests really broke, the script says "ours" and names the test |
| 4 Behavioral changes | Pass, against a local copy of tenantry |
| 5 Build user can't read the sign-in | Pass for the mechanism, on a Linux machine. Not yet in the job itself |
| 6 Only the chosen sign-in | Needs the keys. The workflow gives each step one of them |
| 7 Limits of a try | Needs a real run. `tests/run` checks that tries are counted |
| 8 Patch check | Pass, in `tests/run`. It accepts the fix that a person wrote for Tenantry's move to 0.4, and the checks pass with it. No model has written one yet |
| 9, 10, 12 Merging | Need the branch rules. `tests/run` checks the `age` script for each case |
| 11 Age | Pass in `tests/run`, with real dates of crates.io |
| 13, 14 Shared files | Pass |
| 15 to 16 Releases | The dry run passes in each repository, but finds nothing to publish. The rest needs the environments, and a real release |
| 17 Version without a tag | Pass. The issue names only the runbook, and the log is empty |
| 18, 19 Phone and email | Need the maintainer's accounts |
| 20 Disabled workflow | The watch reads the state of each workflow. Needs a workflow to turn off |
| 21, 22 Joining | Need the pull requests to merge, and Renovate. Its own tool finds `open-capture`, the templates and the workflows in evidence-kit |
| 23 Workflows without keys | Pass, in `scripts/check` |

## Not verified

- Branch rules and security settings of tenantry, sourcery, secret-loader and evidence-kit. Conveyance and tenant-adapters had no branch rules, and their alerts were off.
- That GitHub needs no approval for a file without an owner. Test 9 shows it. If it fails, nothing merges unattended until there is another way.
- That Renovate knows the age of a Rust release, and that Mend runs it with Rust 1.100. Tests 9 and 11.
- What a subscription run does when the allowance ends. The documentation doesn't say whether it can use paid extra usage, so turn that off to be sure.
- Whether a revoked Claude subscription token stops at once. Runbook 4 says how to revoke one.
- The cost of a model run. None was measured.
- That the limits of Healthchecks.io's free plan are current. Its own site wasn't reachable, so this comes from its source code and a search result.
