# moon-sightings

Public data: the date each Islamic month starts, by moon-sighting committee. It is public domain (CC0), and the Sun & Sky
app and any other app may read it.

- To update the data, follow `UPDATING.md` exactly. The guard is `tools/validate.py`: never weaken it to make an
  entry pass.
- Push to `main` directly. One commit per run.
- To add or rename a committee, edit `committees.json` (keys are role-based: name the office, never a person).
- Never copy content from astronomycenter.net (ICOP): its terms forbid it.
- Never commit secrets.
