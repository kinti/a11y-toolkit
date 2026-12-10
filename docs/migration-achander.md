# Migrating to Achander

Starting with 5.57.0, Achander is the name of the web accessibility engine
previously presented as a11y-toolkit. It audits pages, guides corrections,
records reviewable evidence, and checks for regressions in CI.

| Surface | Name or command |
| --- | --- |
| GitHub | [`kinti/achander`](https://github.com/kinti/achander) |
| PyPI | `a11y-toolkit` |
| npm | `@kinti/a11y-toolkit` |
| CLI | `achander` |
| Existing CLI commands | `a11ytoolkit` (Python), `a11y-toolkit` (npm) |
| Python imports | `a11y_toolkit` |
| MCP identifier | `io.github.kinti/a11y-toolkit` |
| MCP executable | `a11y-toolkit-mcp` |

## Use the new command

Upgrade through the package manager you used to install the toolkit. For a
one-off run, use any of these commands. The first two return a contrast
ratio of `4.54`. The third starts the existing MCP server over stdio.

```sh
uvx --from a11y-toolkit achander pair '#767676' '#ffffff'
npx -y -p @kinti/a11y-toolkit achander pair '#767676' '#ffffff'
uvx --from a11y-toolkit a11y-toolkit-mcp
```

Existing scripts, MCP client configurations, tool names, report formats and
finding fingerprints use the same contracts. Client display names are local
configuration. New examples use `achander` as the local server name, while
existing clients can keep `a11y-toolkit`. See [client setup](clients.md).

## Update source checkouts and dependencies

```sh
git remote set-url origin https://github.com/kinti/achander.git
git fetch origin
```

For Git-installed dependencies, keep the same package name and pinned
commit in the requirement. Replace the repository URL with
`https://github.com/kinti/achander.git`. GitHub redirects the old repository
URL while the old name is unused. Prefer the new URL for direct downloads,
remote CI includes, badges and scripts. Existing release tags and commit
SHAs identify the same source. Keep sealed evidence packs and versioned
reports as published, including the URLs recorded at the time.

## Release and verify

1. Prepare both READMEs and the changelog with the code. Run `make visual`
   to regenerate the terminal demos and the social preview. The generator
   uses Playwright, Chromium and Pillow. Use the resulting
   `docs/social-preview.png` in the repository's social preview settings.
2. Before pushing a release tag, verify the trusted publishers. PyPI uses
   `kinti/achander`, `publish.yml` and the `pypi` environment. npm uses
   `kinti/achander` and `npm.yml`. The MCP Registry job uses GitHub OIDC
   and publishes the existing MCP identifier with the updated title and
   repository URL.
3. Run `make test`. Use `make release V=X.Y.Z` for a new version, following
   the [release workflow](ARCHITECTURE.md#release-workflow).
4. Verify the exact tagged version on PyPI, npm and the MCP Registry.
   Install the tagged distribution in an isolated environment, run both
   CLI names and check MCP `initialize` and `tools/list`. Verify the old
   and new GitHub URLs and the public links to the source files.
5. If a registry publish fails after the tag goes live, inspect that job
   and correct the publishing configuration. Rerun the failed workflow
   for that tag. Published versions are immutable. Changes to package
   contents require a new version.
