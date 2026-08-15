# My Learning Bot

A small, dependency-free Python study companion that runs in the terminal.

## Run it

```bash
python learning_bot.py
```

Inside the bot:

```text
list
study python
quiz python
progress
help
quit
```

You can also run individual commands:

```bash
python learning_bot.py list
python learning_bot.py study python
python learning_bot.py quiz python --questions 3
python learning_bot.py progress
```

Quiz results are saved in `.learning_progress.json`, which is local to this project
and can be deleted if you want to reset your progress. Add or edit topics in
`lessons.json` using the existing lesson format.

## Test it

```bash
python -m unittest -v
```