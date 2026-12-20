# AGENTS.md

A voice agent built with Pipecat and the LimOps Realtime API.

- `bot.py`: the whole agent, with its instructions, greeting, functions and pipeline. The Pipecat runner
  calls `bot()` for each session.
- `evals/receptionist.yaml`: conversations that test the agent.

## Commands

```bash
uv sync                                              # install
uv run bot.py                                        # start the bot, needs LIMOPS_API_KEY in .env
uv run pipecat eval run evals/receptionist.yaml -v   # test it, from another terminal
uv run ruff check . && uv run ruff format . && uv run pyright
```

## Rules

- LimOps is a speech-to-speech model: it detects turns, transcribes, thinks and speaks. Don't add an
  STT, TTS or VAD to the pipeline.
- A `TTSSpeakFrame` is spoken as written. An `LLMRunFrame` lets the model choose its words.
- The agent is heard, not read. Ask for short replies in the instructions, without lists or formatting.
- A function's name, docstring and parameters are what the model sees. Pass `result_callback` a short
  text that tells it what happened, errors included.
- When you change what the agent does, add a scenario that has it do so.
- Never commit `.env`. If a key is missing, ask the developer.

## Documentation

- LimOps Realtime API: https://www.limops.net/api/docs/realtime
- `pipecat-limops`: https://github.com/LimOpsFR/pipecat-limops
- Pipecat: https://docs.pipecat.ai/. It changes often, so check it rather than rely on memory.
