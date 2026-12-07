# commit-buddy

Reads your staged git diff and suggests 3 conventional commit messages so you can commit cleanly in seconds.

## Features

- Inspects `git diff --cached` using zero-dependency heuristics (file paths, extensions, add/delete ratio, fix keywords, inferred scope).
- Suggests 3 conventional commit options (`feat`, `fix`, `docs`, `test`, `ci`, `chore`, `refactor`), capped at 72 characters.
- Interactive picker (`1`/`2`/`3`, `e` to edit, `q` to quit), plus `--dry-run` and `--yes` for scripts.
- Optional `--llm` mode with Gemini or an OpenAI-compatible API, with automatic fallback to local heuristics on errors.
- Clear error messages when not inside a git repo or when nothing is staged.

![commit-buddy demo](docs/demo.svg)

## Install

```bash
cd projects/commit-buddy
python -m venv .venv
# On Windows: .venv\Scripts\activate
# On macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
```

Optional LLM setup:

```bash
cp .env.example .env
# Add your GEMINI_API_KEY to .env
```

## Usage

Preview suggestions on the included sample diff without touching git:

```bash
commit-buddy --diff-file examples/sample.diff
```

Sample output:

```text
  1. fix(auth): resolve issue in token.py
  2. fix(auth): handle edge case in token.py
  3. refactor(auth): harden token.py
```

Stage changes and commit interactively:

```bash
git add -A
commit-buddy
```

Non-interactive flags:

```bash
commit-buddy --dry-run
commit-buddy --yes
commit-buddy --llm --dry-run
commit-buddy --llm --llm-provider openai --dry-run
```

Gemini remains the default provider. For OpenAI-compatible endpoints, set
`OPENAI_API_KEY` and optionally `OPENAI_MODEL` (default `gpt-4o-mini`) and
`OPENAI_BASE_URL` (default `https://api.openai.com/v1`) in your environment
or `.env`. The base URL should include the API version path, such as `/v1`.

## Running tests

```bash
pytest -q
```

## Contributing

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for setup and commit guidelines.

### Good first issues

1. Add `--type <type>` flag to force a specific conventional commit type while still suggesting subjects.
2. Detect breaking changes (`!` suffix and `BREAKING CHANGE:` footer prompt) when public function signatures are removed.
3. Add support for an OpenAI-compatible `--llm-provider openai` option alongside Gemini.

## Roadmap

- [ ] Git `prepare-commit-msg` hook installer (`commit-buddy --install-hook`)
- [ ] Configurable scope aliases via `.commitbuddy.json`
- [ ] Optional commit body generation for multi-file diffs
