## AI-Backed Quant Trading Bot (Probability-Driven)

Bu proje, likidite ve order flow odaklı, matematiksel edge esaslı bir quant trading botunun mimarisi ve Phase 1 prototipi için başlangıç iskeletini içerir.

### Yapı

- `backend/`
  - `core/`
    - `config.py` — genel ayarlar, risk parametreleri, exchange ayarları
    - `models.py` — domain modelleri (OrderBookSnapshot, TradePrint, Zone, Position vs.)
  - `data/`
    - `ingestion.py` — WebSocket üzerinden borsa verisi toplama (Binance/Bybit için iskelet)
    - `storage.py` — Redis / TimescaleDB için arayüz iskeleti
  - `liquidity/`
    - `scanner.py` — liquidity cluster, thin zone, stop hunt bölgeleri için quant mantık iskeleti
  - `features/`
    - `builder.py` — orderbook + trades + context veriden feature üretim iskeleti
  - `strategy/`
    - `phase1_strategy.py` — Phase 1 non-AI imbalance + liquidity tabanlı strateji iskeleti
    - `backtest.py` — offline backtest için basit iskelet
  - `risk/`
    - `engine.py` — risk per trade, daily loss, correlation kontrolü için risk motoru iskeleti
  - `execution/`
    - `engine.py` — limit ladder / basic execution için iskelet
  - `app.py` — sistemi ayağa kaldıran, bileşenleri birbirine bağlayan giriş noktası

### Phase 1 Hedefi

- WebSocket üzerinden gerçek zamanlı veri toplama iskeleti
- Liquidity scanner (quant logic) iskeleti
- Basit non-AI strateji iskeleti
- Backtest altyapısı için temel sınıflar

### Çalıştırma (ileride)

1. Sanal ortam oluştur:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Phase 1 canlı akış prototipi (örnek):
   ```bash
   python backend/app.py
   ```
3. Backtest (örnek):
   ```bash
   python backend/strategy/backtest.py
   ```

Bu repo şu anda **iskelet** aşamasındadır; dosyalar minimal prototip kodlarıyla doldurulacaktır.

