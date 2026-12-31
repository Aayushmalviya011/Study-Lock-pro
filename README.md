# StudyLock Pro

A Windows 11 study-session lockdown app. This repository currently contains the
tested core logic (schedule, typing challenge, domain allowlist, emergency
recovery codes, and the SQLite database).

## Run the tests

```
pip install -r requirements.txt
python -m pytest -v
```

GitHub Actions also runs the tests on a Windows machine on every push
(see `.github/workflows/tests.yml`).

## Status

- Core logic and database: implemented and tested.
- Graphical interface, browser lockdown, startup and installer: not yet built.
