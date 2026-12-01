# Contributing to baldy-closure-routes

Corrections are the most useful thing you can send: a route that crosses the
closure line, a trail number that's wrong, a road that's gated, a reading of
the order that differs from mine. Open an issue, or a pull request if you have
the fix.

## Before you open a pull request

- If you changed a script, rebuild the maps with the commands in the
  [README](README.md#rebuild-the-maps) and commit the new `maps/` output with it.
- `python -m compileall -q scripts` should pass (CI runs it).
- Add a line under `## [Unreleased]` in [CHANGELOG.md](CHANGELOG.md) if the change is
  something a reader would notice. The changelog is checked in CI by
  [patchnotes](https://github.com/Londopy/patchnotes).
- Fill in the pull request template, including the **AI tools** section.
- Sign the [CLA](CLA.md) when the check asks (once).

## AI-assisted contributions

You may use AI tools to help write a contribution. Three rules, which the
CLA makes binding:

- **Say so in the pull request.** The template has a section for it: which
  tool, and what it did (drafted the change, wrote the tests, explained the
  code, translated the docs, wrote the description). "None" is a fine answer.
  A check on every pull request fails until the section is filled in.
- **You are the author.** Read and understand everything the tool produced
  before you submit it; you are answerable for it in review exactly as for
  code you typed. A pull request whose author cannot explain a change is
  sent back. Commits and files name people, not tools: an AI tool is never
  listed as an author or co-author, and commits carry no "Generated with"
  footers. The check rejects both.
- **No laundering.** Do not submit output that reproduces someone else's
  work under a license incompatible with this project's licenses, or that you
  have no right to license. If a tool hands you a recognizable chunk of
  another project, leave it out.

An undisclosed AI-assisted contribution is closed when discovered, whatever
its quality. Disclosed ones are reviewed like any other, and labeled
`ai-assisted`.

The same goes for issues: if an AI tool wrote or summarized a bug report,
say so in it.

## Contributor License Agreement

Your first pull request gets a comment from the CLA check asking you to
accept [`CLA.md`](CLA.md) by replying with one sentence. You keep the
copyright in your work; the agreement gives the project a license to
distribute it under its licenses (or another open license, never a
proprietary one) and a patent license for what your contribution
necessarily uses, and it records that the work is yours to give,
AI-assisted or not. Every author of a commit in the pull request signs once,
and that covers all their later pull requests. Companies contributing on
behalf of employees can open an issue naming the covered accounts instead.
