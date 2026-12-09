# bot-migrate: rules for people and agents

## Delivery

- `main` changes only through a pull request with green CI. Never push to `main` directly
  (`git config core.hooksPath .githooks` enables the guard; the repository has no server rule).
- Conventional Commits.
- Before a pull request: `uv run ruff format .`, `uv run ruff check .`, `uv run mypy`,
  `uv run pytest`. New or changed lines need 80% test coverage.
- Dependencies are exact pins plus `uv.lock`. Shared libraries follow the central version policy;
  CI rejects a different version.

## Layout

- `src/bot_migrate/modules/auto_reply/{domain,application,infrastructure}`: the only feature.
  `domain` imports no framework; `application` depends on `domain` only.
- `domain/`: concepts shared by features. `infrastructure/`: composition root (`container.py`)
  and observability.
- `presentation/bot/`: Telegram only (handlers, middlewares, sending).
- `runtime/`: the process entry point (`python -m bot_migrate`).
- Texts live in `i18n/locales/{uz,ru,en}/*.ftl`: every key in all three, same variables.

## Data and behaviour

- `config.json`, `state.json` and `.env` are read from the working directory.
- The auto-reply and the connection notices are settings in `config.json`; Fluent holds only
  their defaults.
- Tests drive the bot through a real Dispatcher with a fake Telegram session (`tests/conftest.py`).

## Safety

- Never commit `.env` or plain secrets. sops is wired: `.sops.yaml` holds the shared age public
  key, and encrypted files carry the `.enc.` infix under `secrets/`. Encrypt and decrypt:
  `sops encrypt --filename-override secrets/prod.enc.env --output secrets/prod.enc.env .env`
  and on the server `sops decrypt --output .env secrets/prod.enc.env && chmod 600 .env`.
- Never log or report tokens, passwords or private messages.
