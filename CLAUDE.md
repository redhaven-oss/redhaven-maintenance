# redhaven-maintenance

Install the tools once with `pip install -r requirements.txt`. Run `scripts/check` before you finish a change. It runs what CI runs: the linters of the shell scripts, the Python scripts and the workflows, and `tests/run`, which tests each script that decides something.

`docs/design.md` says what each part does and why. When a change makes a sentence there wrong, correct it in the same pull request.

`shared/` holds the files that the Rust repositories share. The next daily run copies a change to all of them.

## Pull requests and releases

The maintainer gives an agent that works at their request this standing permission, for its own pull requests:

- Commit, push, and open the pull request without asking, when the work is ready and you know of no unresolved blocker.
- Merge it without asking, when each check passes, it has no conflict, and each review comment has an answer. Then go on with the next part of the task.
- Release without asking, on the same terms, also when the merge itself publishes.

Ask the maintainer first about new spending, a deletion of data, the disclosure of a security problem, or the direction of the product. A pull request of another person is theirs to decide. What they say in a task wins over this section.
