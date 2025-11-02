# merapopi-algo-master

Automated EMA Crossover Algo integrated with Dhan API (Bracket Order support).
This repository is **GitHub-ready** and safe to upload — do **not** commit your `.env` or real `config.yaml`.

## Quick start

1. Clone repository or unzip.
2. Copy example env and config:
   ```bash
   cp .env.example .env
   cp config.yaml.example config.yaml
   ```
3. Edit `.env` and `config.yaml` with your Dhan and Telegram credentials.
4. Create virtual environment and install:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
5. Run:
   ```bash
   python3 main.py
   ```

## Notes
- Keep repo private for safety.
- Tokens in `.env` are mandatory and should never be pushed to GitHub.
- This repo uses bracket orders (BO). Check Dhan docs for allowed segments and min ranges.
