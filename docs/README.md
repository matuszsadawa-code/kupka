# Grid Futures Trader - Dokumentacja

## Przegląd

Grid Futures Trader to zaawansowana aplikacja do automatycznego grid tradingu na giełdzie BingX Futures (USDT-M). Aplikacja została zaprojektowana zgodnie z zasadami Clean Architecture i Hexagonal Architecture, zapewniając wysoką jakość kodu, testowalność i łatwość utrzymania.

## Struktura Dokumentacji

- [**ARCHITECTURE.md**](../ARCHITECTURE.md) - Szczegółowy opis architektury aplikacji
- [**API.md**](./API.md) - Dokumentacja API endpoints
- [**DEPLOYMENT.md**](./DEPLOYMENT.md) - Instrukcje wdrożenia i konfiguracji
- [**DEVELOPMENT.md**](./DEVELOPMENT.md) - Przewodnik dla deweloperów
- [**TRADING_LOGIC.md**](./TRADING_LOGIC.md) - Logika grid tradingu
- [**SECURITY.md**](./SECURITY.md) - Bezpieczeństwo i najlepsze praktyki

## Szybki Start

1. **Instalacja zależności**:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install -e ".[dev]"
   ```

2. **Konfiguracja**:
   ```bash
   cp .env.example .env
   # Edytuj .env z własnymi kluczami API
   ```

3. **Uruchomienie**:
   ```bash
   uvicorn app.main:app --reload
   ```

## Główne Funkcjonalności

- **Grid Trading**: Automatyczne zarządzanie siatką zleceń z indywidualnymi Take Profit
- **Multi-Strategy**: Obsługa wielu strategii na tej samej parze walutowej
- **Real-time Monitoring**: WebSocket streams i live dashboard
- **Risk Management**: Zaawansowane mechanizmy kontroli ryzyka
- **Web Interface**: Nowoczesny panel administracyjny

## Technologie

- **Backend**: FastAPI, SQLAlchemy, asyncio
- **Frontend**: Jinja2, TradingView widgets, HTMX
- **Database**: SQLite (dev) / PostgreSQL (prod)
- **Exchange**: BingX Futures API
- **Monitoring**: Structured logging, Prometheus metrics

## Wsparcie

Dla pytań technicznych i wsparcia, sprawdź dokumentację w folderze `docs/` lub skontaktuj się z zespołem deweloperskim.