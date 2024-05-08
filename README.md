# reff-discord
RE:FF Discord Bot

## Developing

**reff-discord** uses [PDM](https://github.com/pdm-project/pdm) as package & dependency manager.

After having PDM available, install the development dependencies:

```shell
git clone https://github.com/Shivelight/reff-discord
cd reff-discord
pdm install
```

Activate the virtual environment:

```shell
pdm venv activate
```

Create `.env` (see `.env.example`) and then migrate the database:

```shell
alembic upgrade head
```

Run the bot:

```shell
python -m reff
```
