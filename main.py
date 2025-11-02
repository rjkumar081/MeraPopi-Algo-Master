#!/usr/bin/env python3
import os
import time
import yaml
import logging
from utils.dhan_api import DhanAPI
from strategies.ema_strategy import EMAStrategy

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

def load_config(path='config.yaml'):
    import dotenv, os
    from pathlib import Path
    # load .env if present
    if Path('.env').exists():
        from dotenv import load_dotenv
        load_dotenv()
    with open(path, 'r') as f:
        return yaml.safe_load(f)

def telegram_send(cfg, message):
    try:
        tg = cfg.get('telegram', {})
        if not tg.get('enabled'):
            return
        import requests, os
        token = os.getenv('TELEGRAM_TOKEN') or tg.get('bot_token')
        chat_id = os.getenv('TELEGRAM_CHAT_ID') or tg.get('chat_id')
        url = f'https://api.telegram.org/bot{token}/sendMessage'
        requests.post(url, json={'chat_id': chat_id, 'text': message}, timeout=10)
    except Exception as e:
        logger.exception('Telegram send failed: %s', e)

def main():
    cfg = load_config()
    dh = DhanAPI(cfg)
    strat = EMAStrategy(dh, cfg, telegram_func=telegram_send)
    interval = cfg['trade'].get('check_interval_seconds', 60)
    telegram_send(cfg, 'Algo started ✅')
    logger.info('Starting loop, checking every %s seconds', interval)
    try:
        while True:
            try:
                strat.run_once()
            except Exception as ex:
                logger.exception('Error in run_once: %s', ex)
                telegram_send(cfg, f'Error: {ex}')
            time.sleep(interval)
    except KeyboardInterrupt:
        logger.info('Stopped by user')
        telegram_send(cfg, 'Algo stopped ✋')

if __name__ == '__main__':
    main()
