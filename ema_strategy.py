import pandas as pd
import logging

logger = logging.getLogger(__name__)

class EMAStrategy:
    def __init__(self, dhapi, cfg, telegram_func=None):
        self.dh = dhapi
        self.cfg = cfg
        self.symbol = cfg['trade']['symbol']
        self.qty = cfg['trade']['qty']
        self.ema_s = cfg['strategy']['ema_short']
        self.ema_l = cfg['strategy']['ema_long']
        self.stoploss_pct = cfg['strategy']['stoploss_pct']
        self.target_pct = cfg['strategy']['target_pct']
        self.bo_enabled = cfg['trade'].get('bo_enabled', True)
        self.dhan_client_id = cfg['dhan'].get('client_id')
        self.telegram = telegram_func

    def compute_ema(self, series, span):
        return series.ewm(span=span, adjust=False).mean()

    def check_signal(self):
        df = self.dh.get_ohlc(self.symbol, interval='1MIN', days=2)
        if df is None or len(df) < max(self.ema_l + 5, 30):
            logger.warning('Not enough data for signal')
            return None, None
        df['ema_s'] = self.compute_ema(df['close'], self.ema_s)
        df['ema_l'] = self.compute_ema(df['close'], self.ema_l)
        prev = df.iloc[-2]
        last = df.iloc[-1]
        if prev['ema_s'] <= prev['ema_l'] and last['ema_s'] > last['ema_l']:
            return 'BUY', float(last['close'])
        if prev['ema_s'] >= prev['ema_l'] and last['ema_s'] < last['ema_l']:
            return 'SELL', float(last['close'])
        return None, None

    def calc_bo_values(self, entry_price):
        target_price = entry_price * (1 + self.target_pct/100) if self.target_pct > 0 else entry_price
        stop_price = entry_price * (1 - self.stoploss_pct/100) if self.stoploss_pct > 0 else entry_price
        boProfitValue = round(abs(target_price - entry_price), 2)
        boStopLossValue = round(abs(entry_price - stop_price), 2)
        return boProfitValue, boStopLossValue

    def validate_bo_ranges(self, boProfitValue, boStopLossValue, entry_price):
        min_pct = 0.25 / 100
        min_abs = max(0.5, entry_price * min_pct)
        if boProfitValue < min_abs or boStopLossValue < min_abs:
            return False, f'BO values too small: profit {boProfitValue}, sl {boStopLossValue}, min_required {min_abs}'
        return True, ''

    def place_bracket(self, side, entry_price):
        boProfitValue, boStopLossValue = self.calc_bo_values(entry_price)
        ok, msg = self.validate_bo_ranges(boProfitValue, boStopLossValue, entry_price)
        if not ok:
            logger.warning('BO validation failed: %s', msg)
            if self.telegram:
                self.telegram({}, f'BO validation failed: {msg}')
            return None
        product_type = 'BO' if self.bo_enabled else self.cfg['trade'].get('product_type', 'INTRADAY')
        try:
            res = self.dh.place_order(self.dhan_client_id, self.symbol, side, self.qty, product_type=product_type, order_type=self.cfg['trade'].get('order_type','MARKET'), boProfitValue=boProfitValue, boStopLossValue=boStopLossValue)
            logger.info('BO Order Response: %s', res)
            if self.telegram:
                self.telegram({}, f'BO Order placed: {res}')
            return res
        except Exception as e:
            logger.exception('BO order failed: %s', e)
            if self.telegram:
                self.telegram({}, f'BO order failed: {e}')
            return None

    def run_once(self):
        signal, entry_price = self.check_signal()
        if signal:
            logger.info('Signal: %s at price %s', signal, entry_price)
            if self.telegram:
                self.telegram({}, f'Signal: {signal} for {self.symbol} at {entry_price}')
            res = self.place_bracket(signal, entry_price)
            return res
        else:
            logger.debug('No signal')
            return None
