# Grid Futures Trader — Przegląd aplikacji i funkcjonalności

Cel dokumentu:
- Szybkie zapoznanie z architekturą, modułami, warstwami i najważniejszymi funkcjami aplikacji.
- Mapowanie dostępnych endpointów API oraz stron webowych.
- Wskazanie kluczowych modeli danych, logiki domenowej i integracji zewnętrznych.
- Skrócone wskazówki uruchomieniowe i obszary do rozwoju.

## 1) Architektura i technologia

- Backend: FastAPI (asynchroniczny), strukturalny logging (structlog), CORS, statyczne pliki i SSR szablony (Jinja2).
- Warstwy i konwencje (wg Clean/Hexagonal Architecture + DDD):
  - app/core/domain — encje (Strategy, GridParameters), serwisy domenowe (GridCalculatorService), zdarzenia domenowe, value objects.
  - app/core/application — DTO, serwisy aplikacyjne, use-cases, wyjątki.
  - app/infrastructure — persistence (SQLAlchemy, modele, repozytoria, mapery), integracje (Gate.io client/ws), monitoring, messaging (hooki na przyszłość).
  - app/presentation — API (FastAPI routers w v1) i Web (templates + static + htmx/Alpine/JS).
  - app/config — settings (Pydantic settings), database (SQLAlchemy, sesje), dependencies (FastAPI Depends).
- Baza danych: SQLAlchemy (sync + async). Domyślna konfiguracja SQLite w dev (możliwe Postgres w prod).
- WebSocket: /ws/stream — stream aktualizacji (market_data, strategy_update, ping/pong).
- Frontend: SSR z Jinja2, styl Tailwind (przekompilowany CSS), JS: Alpine.js, HTMX, Chart.js, TradingView (tv.js), lightweight-charts. Moduły: api.js, components.js, utils.js, websocket.js, main.js, mobile-optimization.js.

Struktura wejścia aplikacji:
- app/main.py:
  - lifespan startup (create_tables), logging, CORS, mount /static, Jinja2Templates.
  - Include router: app/presentation/api/v1/api_v1_router (prefiks /api/v1).
  - Trasy SSR: "/", "/strategies", "/strategies/create", "/strategies/{id}", "/stats", "/transactions", "/logs", "/test".
  - WebSocket endpoint: /ws/stream (okresowe wysyłanie danych i obsługa subskrypcji/ping).

## 2) Uruchomienie (skrót)

- Wymagane zależności i środowisko wirtualne — patrz docs/README.md i docs/INSTALLATION.md:
  - python -m venv .venv
  - .venv\Scripts\activate (Windows)
  - pip install -e ".[dev]"
- Konfiguracja: .env (na bazie .env.example) lub pydantic settings (app/config/settings.py).
- Start serwera dev:
  - uvicorn app.main:app --reload
  - Domyślnie: http://127.0.0.1:8000

Baza: domyślnie SQLite (Settings.database_url). Podczas startu lifespan = create_tables() tworzy tabele wg metadanych SQLAlchemy.

## 3) Warstwa prezentacji — trasy SSR (HTML)

Pliki szablonów: app/presentation/web/templates/*.html
- base.html — layout bazowy, ładuje CSS, JS, inicjuje WebSocket (initializeWebSocket z websocket.js) i loadInitialData.
- dashboard.html ("/") — dashboard KPI, wykres (Chart.js), listy performerów i zdarzeń, pobiera dane z:
  - /api/v1/stats/overview
  - /api/v1/stats/active-strategies
  - /api/v1/stats/top-performers
  - /api/v1/stats/performance
- strategy_list.html ("/strategies") — lista strategii (Alpine.js), filtrowanie/paginacja, akcje (activate/pause/clone/delete, bulk), używa /api/v1/strategies i WebSocketów do aktualizacji.
- strategy_creator.html ("/strategies/create") — kreator strategii:
  - Pobiera symbole z /api/v1/exchange/symbols.
  - Przelicza siatkę przez POST /api/v1/strategies/calculate-grid.
  - Wizualizacja siatki na wykresie TradingView (tv.js) przez nakładkę overlay w JS.
  - Zapis strategii POST /api/v1/strategies (jako szkic lub od razu do aktywacji).
- strategy_details.html ("/strategies/{id}") — szczegóły strategii (szablon dostępny, logika w JS i API).
- statistics.html ("/stats"), transactions.html ("/transactions"), logs.html ("/logs") — widoki raportowe/operacyjne (dane z /api/v1/stats/*).

Statyczne pliki JS/CSS:
- CSS: app/presentation/web/static/css/output.css (Tailwind build), main.css.
- JS: api.js (klient API, bazowy endpoint /api/v1), components.js, utils.js, main.js, websocket.js, htmx-integration.js, mobile-optimization.js.

## 4) API v1 — endpointy i kontrakty

Router główny:
- app/presentation/api/v1/router.py (prefix: /api/v1)
  - Podłącza: strategies.py, stats.py, exchange.py
  - GET /api/v1/health — prosty health check.

A) Strategies (app/presentation/api/v1/strategies.py; prefix: /api/v1/strategies)
- POST /calculate-grid — kalkulacja siatki bez zapisu (GridCalculationRequest => levels i summary). Walidacja domenowa przez GridCalculatorService.
- POST / — utworzenie strategii (StrategyCreate; draft), wygenerowanie grid_orders wg kalkulacji; Event STRATEGY_CREATED.
- GET / — lista strategii (opcjonalne filtry: status, symbol; paginacja limit/offset). Zwraca StrategyResponse[] (z polami pochodnymi tymczasowo zerowymi).
- GET /{strategy_id} — detale strategii, oblicza levels_count i capital_per_level z GridOrder.
- PUT /{strategy_id} — aktualizacja pól dozwolona dla draft/paused; Event SYSTEM_INFO.
- POST /{strategy_id}/activate — aktywacja dla DRAFT/PAUSED, ustawienie started_at; Event STRATEGY_STARTED.
- POST /{strategy_id}/pause — pauza tylko dla ACTIVE; Event STRATEGY_PAUSED.
- POST /{strategy_id}/stop — zatrzymanie (dla nie STOPPED/DRAFT); Event STRATEGY_STOPPED.
- DELETE /{strategy_id} — usunięcie strategii i danych powiązanych (GridOrder, Fill, Event); tylko DRAFT/STOPPED.
- POST /{strategy_id}/clone — klonowanie strategii do DRAFT.
- POST /bulk/{action} — akcje grupowe: pause/activate/stop.
- POST /pause-all — hurtowa pauza wszystkich ACTIVE.
- POST /{strategy_id}/grid/recalc — rekalkulacja siatki dla DRAFT (nadpisuje grid_orders, update parameters).
- GET /{strategy_id}/grid/levels — szczegóły wszystkich poziomów (GridOrder) posortowane po level_index.

Modele Pydantic: StrategyCreate, StrategyUpdate, StrategyResponse, GridRecalcRequest, BulkActionRequest.

B) Stats (app/presentation/api/v1/stats.py; prefix: /api/v1/stats)
- GET /overview — zagregowane KPI (liczby strategii wg statusów, aktywne BUY/TP, PnL 24h/7d/30d/total, liczba filli, top strategy).
- GET /strategy/{strategy_id} — statystyki strategii (poziomy, PnL, ROI, aktywne zlecenia, liczba cykli, ostatnia aktywność, itp.).
- GET /events — lista zdarzeń (filtrowanie: strategy_id, event_type, level; paginacja; sformatowane EventResponse z ikonami i relative_time).
- GET /performance — szereg czasowy z StatsDaily (agg sum, volume, fees, win_rate, avg_daily_pnl).
- GET /top-performers — najlepsi/najsłabsi wg PnL (dodatnie/neutralne), zwrot ROI% i cycles.
- GET /active-strategies — lista aktywnych z PnL total/24h, cycles, active/total levels i ROI.
- GET /fills — lista filli z opcjonalnym filtrowaniem (strategy_id, side), paginacja.

C) Exchange (app/presentation/api/v1/exchange.py; prefix: /api/v1/exchange)
- GET /ping — test połączenia (server time).
- GET /symbols — symbole futures (USDT) z bieżącą ceną i parametrami (formatowane do frontendu).
- GET /balance — saldo futures (mock gdy brak kluczy API).
- GET /positions — otwarte pozycje (możliwy filtr by symbol).
- GET /orderbook/{symbol} — orderbook (GateIOClient: aktualnie mock).
- GET /ticker/{symbol} — ticker (GateIOClient.get_ticker).
- GET /klines/{symbol} — świece (GateIOClient: aktualnie mock).
- GET /funding-rate/{symbol} — funding rate (GateIOClient: aktualnie mock).
- GET /trading-fees — stawki maker/taker (z kontraktu).
- GET /server-time — czas serwera i delta.

Uwaga: w GateIOClient część metod jest zaimplementowana, ale niektóre endpointy zwracają mock (orderbook, klines, funding_rate) — integracja do dopracowania.

## 5) Modele danych (SQLAlchemy, warstwa persistence)

Pliki: app/infrastructure/persistence/models/*.py

- BaseModel (id, created_at, updated_at) + TimestampMixin. Metoda to_dict. Bazuje na Base z app/config/database.py.
- Strategy:
  - Pola: name, symbol, peak_price, capital_usdt, step_pct, range_pct, tp_pct, leverage, status (Enum: draft/active/paused/stopped/error), started_at, stopped_at, notes.
  - Metryki: total_realized_pnl, total_fees_paid, total_cycles_completed.
  - Relacje: grid_orders, fills, events.
  - Właściwości wyliczane: grid_levels_count, capital_per_level, roi_pct, is_active, is_editable.
  - Indeksy: (symbol, status), (status, created_at).
- GridOrder:
  - Pola: strategy_id, level_index, level_price, allocated_usdt, qty, śledzenie BUY (id/status/filled/avg/placed/filled_at), śledzenie TP (id/price/status/filled/avg/placed/filled_at), cycles_completed, last_event_at, realized_pnl, fees_paid.
  - Enums: OrderStatus (pending/filled/cancelled/expired/idle).
  - Relacje: strategy, fills.
  - Właściwości: is_buy_active, is_tp_active, is_filled_waiting_tp, cycle_pnl, roi_pct, calculate_tp_price(tp_pct), reset_for_new_cycle().
  - Indeksy: poziom, statusy, order_id.
- Fill:
  - Pola: exchange_order_id, exchange_fill_id, strategy_id, grid_order_id, side (BUY/SELL), price, qty, fee, fee_asset, exchange_timestamp, received_at, is_maker, order_type.
  - Właściwości: notional_value, net_value (BUY dodaje fee, SELL odejmuje), fee_rate.
  - Indeksy: po strategii, timestampy, order_id, (grid_order_id, side).
- Event:
  - Typy: EventType (strategy_created/started/paused/stopped/error, order_*, grid_level_*, exchange_*, system_*).
  - Poziomy: EventLevel (debug/info/warning/error/critical).
  - Pola: event_type, level, message, details (JSON string z helperem details_dict), strategy_id, grid_order_id, exchange_order_id, source, user_id.
  - Fabryki: create_strategy_event, create_order_event, create_system_event.
  - Indeksy po kategoriach i czasie.
- StatsDaily:
  - Dzienny agregat: total_buy/sell_orders/volume, realized_pnl/fees/net_pnl, cycles_completed, avg_cycle_duration, ceny (min/max/avg), ROI%, win_rate%, link do Strategy.
  - Unikalność: (date, strategy_id), indeksy po (date, symbol) i (strategy_id, date).
  - Właściwości: total_orders, total_volume, avg_order_size, fee_rate_pct.
- StatsStrategy:
  - Lifetime metryki: total_* (orders/volume/pnl/fees/net_pnl), grid performance (cycles), best/worst cycle/daily, risk (max_drawdown), timing (first/last_trade_at), bieżący stan, ROI%, win_rate%, avg_pnl_per_cycle, trading_days.
  - Relacja do Strategy.

## 6) Domena i logika biznesowa

- Encje domenowe (app/core/domain/entities/strategy.py):
  - Strategy (AggregateRoot): nazwa, symbol, grid_params (VO), status (DRAFT/ACTIVE/PAUSED/STOPPED/ERROR), created/updated/started, notes.
  - Metody: update_name, update_grid_params (tylko DRAFT/PAUSED), activate (ustawia started_at, dodaje event StrategyActivated), pause (StrategyPaused), stop (StrategyStopped), mark_error (StrategyError), can_be_deleted, is_active.
  - GridParameters (ValueObject): peak_price, capital_usdt, step_pct, range_pct, tp_pct, leverage; walidacje; własności: levels_count, capital_per_level.
- Serwis domenowy: GridCalculatorService (app/core/domain/services/grid_calculator.py):
  - calculate_grid(GridParameters, min_order_size=0.001) => GridCalculationResult (levels, total_levels, total_capital, price_range).
  - Każdy poziom (GridLevel): level_index, price (rounded), allocated_usdt, quantity (rounded, min size), tp_price (rounded).
  - validate_grid_parameters => lista błędów (>= 2 levels, <= 100 levels, capital_per_level >= 1 USDT).
  - calculate_total_exposure, calculate_max_drawdown_estimate (proste heurystyki ryzyka).
- Aplikacja/DI:
  - app/config/dependencies.py — get_db (AsyncSession), get_strategy_repository (SQLAlchemyStrategyRepository), get_grid_calculator_service (lru_cache), get_strategy_service (składanie).
- Modele persistent i domenowe są rozdzielone (odpowiedzialność warstw), mapping wykorzystywany w strategii tworzenia/recalc przez wartości z GridCalculatorService.

## 7) Integracje zewnętrzne

- GateIOClient (app/infrastructure/external/gate_io/client.py):
  - Obsługa podpisywania żądań, retry z exponential backoff, rate-limiting, testnet/production (z environment variables).
  - Endpoints: kontrakty, tickery, pozycje, saldo, klines, orderbook, funding, place/cancel/get order.
  - get_usdt_symbols_for_frontend — przygotowanie listy symboli do frontendu (bieżące ceny, wolumeny, precyzje, fee, dźwignia).
  - Uwaga: część metod zwraca dane mock (orderbook/klines/funding_rate) — do uzupełnienia w realnej integracji.
- get_gate_client — zwraca singleton klienta (lazy init).

## 8) WebSocket: /ws/stream

- ConnectionManager z listą aktywnych połączeń.
- Po podłączeniu — wysyła komunikat „connection”.
- send_periodic_updates() co 2 sekundy — market_data (BTC/USDT, ETH/USDT przykładowe wartości) i co 10 sekund strategy_update (mock metryk).
- Obsługa wiadomości: "ping" => "pong", "subscribe" => "subscription_confirmed".
- Frontend: używane w strategy_list.html (setupWebSocket) i ogólnie base.html (initializeWebSocket w websocket.js).

## 9) Konfiguracja i baza danych

- Settings (app/config/settings.py) — Pydantic BaseSettings, domyślna konfiguracja:
  - app_name, app_version, debug; database_url (domyślnie SQLite absolute path), echo; Gate.io testnet/prod; CORS origins; Redis (na przyszłość); log_level/format; trading param defaults; monitoring; worker config; security (secret_key, token expiry).
  - Walidacje: database_url (sqlite abs path), gate credentials (min length).
- Database (app/config/database.py):
  - Deklaratywna baza: Base = declarative_base().
  - Inicjalizacja engine + async_engine (dla SQLite używa StaticPool).
  - SessionLocal i AsyncSessionLocal; get_async_session() (yield + rollback on error); create_tables/drop_tables; db_manager wrapper.

## 10) Przepływy funkcjonalne

- Tworzenie nowej strategii:
  1) Użytkownik w Strategy Creator wybiera symbol, parametry (peak, capital, step_pct, range_pct, tp_pct, leverage).
  2) „Przelicz Siatkę” => POST /api/v1/strategies/calculate-grid; wynik levels + summary; wizualizacja overlay na wykresie.
  3) Zapis jako szkic lub aktywacja => POST /api/v1/strategies; tworzy Strategy + GridOrders + Event STRATEGY_CREATED; ewentualnie użytkownik może aktywować.
- Zarządzanie strategią:
  - Lista strategii (filtrowanie, sortowanie, paginacja), akcje: activate/pause/stop/clone/delete; bulk pause/activate/stop; „pause-all”.
  - Szczegóły strategii (poziomy gridu, metryki) — /{id} i GET /{id}/grid/levels.
- Dashboard i monitoring:
  - KPI: /api/v1/stats/overview; Top performers: /api/v1/stats/top-performers; Active strategies: /api/v1/stats/active-strategies; Events: /api/v1/stats/events.
  - Wykres wydajności (30 dni domyślnie): /api/v1/stats/performance.
- Integracje wymiany:
  - Symbole z cenami: /api/v1/exchange/symbols; saldo/pozycje; tickery; klines; orderbook; opłaty; czas serwera.

## 11) Uwagi, bezpieczeństwo i rozszerzenia

- CORS: allow_origins=["*"] w dev. W produkcji zawęzić do zaufanych hostów.
- Credentials: sekret i klucze Gate.io poprzez ENV / .env (Settings).
- GateIOClient: dokończyć realne wywołania dla orderbook/klines/funding; rozważyć cache i lepszą obsługę błędów.
- Persistencja: aktualny mechanizm create_tables przy starcie; rozważyć migracje (Alembic) w produkcji.
- Monitoring/Metrics: Settings.enable_metrics/promy (porty ustawione), ale brak routera metryk — do dodania.
- Testy: obecne katalogi tests/unit, tests/integration, tests/e2e — rozbudować zgodnie z docs/TESTING.md.
- Logging: structlog JSONRenderer; łatwa integracja z ELK/Datadog.

## 12) Szybki spis plików kluczowych

- app/main.py — punkt wejścia; SSR, WebSocket, routery, CORS, static, Jinja2, lifespan.
- app/presentation/api/v1/ — router.py, strategies.py, stats.py, exchange.py.
- app/presentation/web/templates/ — dashboard.html, strategy_list.html, strategy_creator.html, ... (base.html layout).
- app/presentation/web/static/js/ — api.js (klient API), websocket.js, main.js, utils.js, components.js, mobile-optimization.js, htmx-integration.js.
- app/core/domain/entities/strategy.py, app/core/domain/services/grid_calculator.py — domena/algorytmy.
- app/infrastructure/persistence/models/ — strategy.py, grid_order.py, fill.py, event.py, stats.py.
- app/infrastructure/external/gate_io/client.py — klient Gate.io.
- app/config/ — settings.py, database.py, dependencies.py.

## 13) Przykładowe wywołania API

- Kalkulacja siatki:
  - POST /api/v1/strategies/calculate-grid
    - body: { peak_price, capital_usdt, step_pct, range_pct, tp_pct, leverage }
    - response: { success, data: { levels[], summary } }
- Lista strategii:
  - GET /api/v1/strategies?status=active&amp;symbol=BTC_USDT&amp;limit=50&amp;offset=0
- Aktywacja strategii:
  - POST /api/v1/strategies/{id}/activate
- Rekalkulacja siatki:
  - POST /api/v1/strategies/{id}/grid/recalc

## 14) Podsumowanie

Aplikacja jest kompletnym szkieletem systemu do grid tradingu:
- Solidny podział na warstwy (DDD/Clean Architecture).
- SSR panel administracyjny z nowoczesnym UI, wsparciem WebSocket i interaktywnymi komponentami.
- Bogaty zestaw endpointów API do zarządzania strategiami, statystykami i integracją z giełdą.
- Logika domenowa gridu (wyliczenia poziomów, walidacje i estymacje ryzyka) jest dobrze odseparowana i testowalna.

Obszary do rozwinięcia w next steps:
- Dokończenie integracji Gate.io (orderbook, klines, funding jako realne wywołania).
- Dodanie warstwy usług tradingowych (realne wystawianie/zarządzanie zleceniami) i workerów.
- Metr yki Prometheus i dashboard monitoringu.
- Uspójnienie modeli Strategy (domena vs. persistence) i ewentualny mapper w aplikacji/usłudze.
- Migracje DB (Alembic) i CI/CD.
