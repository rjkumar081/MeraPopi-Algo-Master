import os
import requests
from datetime import datetime, timedelta
import pandas as pd

class DhanAPI:
    def __init__(self, cfg):
        self.cfg = cfg.get('dhan', {})
        self.base = cfg.get('dhan_base', 'https://api.dhan.co')
        # use env overrides if present
        self.client_id = os.getenv('DHAN_CLIENT_ID') or self.cfg.get('client_id')
        self.access_token = os.getenv('DHAN_ACCESS_TOKEN') or self.cfg.get('access_token')
        self.headers = {
            'Content-Type': 'application/json',
            'client-id': str(self.client_id),
            'access-token': str(self.access_token),
            'Accept': 'application/json'
        }

    def get_ltp(self, security_id):
        url = f'https://api.dhan.co/marketfeed/quote?symbol={security_id}'
        r = requests.get(url, headers=self.headers, timeout=10)
        r.raise_for_status()
        data = r.json()
        return float(data['data']['last_traded_price'])

    def get_ohlc(self, security_id, interval='1MIN', days=1):
        end = datetime.now()
        start = end - timedelta(days=days)
        url = 'https://api.dhan.co/charts/advanceChart'
        params = {
            'symbol': security_id,
            'exchangeSegment': 'NSE_EQ',
            'instrument': 'EQUITY',
            'interval': interval,
            'from': start.strftime('%Y-%m-%dT%H:%M:%S'),
            'to': end.strftime('%Y-%m-%dT%H:%M:%S')
        }
        r = requests.get(url, headers=self.headers, params=params, timeout=10)
        r.raise_for_status()
        data = r.json().get('data', [])
        df = pd.DataFrame(data)
        if df.empty:
            return df
        df['close'] = df['close'].astype(float)
        return df

    def place_order(self, dhan_client_id, security_id, transaction_type, quantity, product_type='INTRADAY', order_type='MARKET', price=None, trigger_price=None, boProfitValue=None, boStopLossValue=None, correlation_id=None):
        url = f'https://api.dhan.co/v2/orders'
        payload = {
            'dhanClientId': str(dhan_client_id),
            'correlationId': correlation_id or f'cid-{int(time.time()*1000)}',
            'transactionType': transaction_type,
            'exchangeSegment': 'NSE_EQ',
            'productType': product_type,
            'orderType': order_type,
            'validity': 'DAY',
            'securityId': str(security_id),
            'quantity': int(quantity),
            'disclosedQuantity': '',
            'price': price or '',
            'triggerPrice': trigger_price or '',
            'afterMarketOrder': False,
            'amoTime': '',
            'boProfitValue': boProfitValue if boProfitValue is not None else '',
            'boStopLossValue': boStopLossValue if boStopLossValue is not None else ''
        }
        r = requests.post(url, json=payload, headers=self.headers, timeout=10)
        r.raise_for_status()
        return r.json()
