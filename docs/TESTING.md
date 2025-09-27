# Testing Guide

## Overview

This document outlines the comprehensive testing strategy for the Grid Futures Trader application, including unit tests, integration tests, end-to-end tests, and performance testing.

## Testing Philosophy

Our testing approach follows the **Testing Pyramid** principle:

```
        /\
       /  \
      / E2E \     <- Few, slow, expensive
     /______\
    /        \
   /Integration\ <- Some, medium speed
  /__________\
 /            \
/  Unit Tests  \   <- Many, fast, cheap
/______________\
```

### Testing Principles

1. **Test-Driven Development (TDD)** - Write tests before implementation
2. **Behavior-Driven Development (BDD)** - Tests describe business behavior
3. **Fast Feedback** - Tests should run quickly and provide immediate feedback
4. **Isolation** - Tests should be independent and not affect each other
5. **Repeatability** - Tests should produce consistent results
6. **Comprehensive Coverage** - Aim for 80%+ code coverage

## Test Structure

### Directory Organization

```
tests/
├── unit/                    # Unit tests
│   ├── core/
│   │   ├── domain/
│   │   │   ├── test_strategy.py
│   │   │   ├── test_grid_order.py
│   │   │   └── test_value_objects.py
│   │   └── application/
│   │       ├── test_strategy_service.py
│   │       ├── test_grid_calculator.py
│   │       └── test_pnl_service.py
│   ├── infrastructure/
│   │   ├── test_exchange_client.py
│   │   ├── test_repositories.py
│   │   └── test_database.py
│   └── presentation/
│       ├── test_api_endpoints.py
│       └── test_websocket.py
├── integration/             # Integration tests
│   ├── test_strategy_workflow.py
│   ├── test_order_lifecycle.py
│   ├── test_database_integration.py
│   └── test_exchange_integration.py
├── e2e/                     # End-to-end tests
│   ├── test_complete_trading_flow.py
│   ├── test_web_interface.py
│   └── test_api_integration.py
├── performance/             # Performance tests
│   ├── test_load_testing.py
│   ├── test_stress_testing.py
│   └── test_benchmark.py
├── fixtures/                # Test data and fixtures
│   ├── strategies.json
│   ├── market_data.json
│   └── exchange_responses.json
├── mocks/                   # Mock objects and stubs
│   ├── exchange_mock.py
│   ├── database_mock.py
│   └── websocket_mock.py
└── conftest.py             # Pytest configuration and fixtures
```

## Unit Testing

### Core Domain Tests

```python
# tests/unit/core/domain/test_strategy.py
import pytest
from decimal import Decimal
from datetime import datetime
from app.core.domain.entities.strategy import Strategy, StrategyStatus
from app.core.domain.value_objects import Money, Percentage, Symbol

class TestStrategy:
    """Test Strategy domain entity."""
    
    def test_create_strategy_with_valid_parameters(self):
        """Test creating a strategy with valid parameters."""
        strategy = Strategy(
            name="Test Grid Strategy",
            symbol=Symbol("BTC_USDT"),
            peak_price=Money(Decimal("50000")),
            capital=Money(Decimal("1000")),
            step_percentage=Percentage(Decimal("2")),
            range_percentage=Percentage(Decimal("20")),
            tp_percentage=Percentage(Decimal("1"))
        )
        
        assert strategy.name == "Test Grid Strategy"
        assert strategy.symbol.value == "BTC_USDT"
        assert strategy.peak_price.amount == Decimal("50000")
        assert strategy.capital.amount == Decimal("1000")
        assert strategy.status == StrategyStatus.DRAFT
    
    def test_strategy_validation_invalid_range(self):
        """Test strategy validation with invalid range."""
        with pytest.raises(ValueError, match="Range percentage must be greater than step percentage"):
            Strategy(
                name="Invalid Strategy",
                symbol=Symbol("BTC_USDT"),
                peak_price=Money(Decimal("50000")),
                capital=Money(Decimal("1000")),
                step_percentage=Percentage(Decimal("10")),
                range_percentage=Percentage(Decimal("5")),  # Invalid: less than step
                tp_percentage=Percentage(Decimal("1"))
            )
    
    def test_strategy_activation(self):
        """Test strategy activation."""
        strategy = Strategy(
            name="Test Strategy",
            symbol=Symbol("BTC_USDT"),
            peak_price=Money(Decimal("50000")),
            capital=Money(Decimal("1000")),
            step_percentage=Percentage(Decimal("2")),
            range_percentage=Percentage(Decimal("20")),
            tp_percentage=Percentage(Decimal("1"))
        )
        
        strategy.activate()
        
        assert strategy.status == StrategyStatus.ACTIVE
        assert strategy.started_at is not None
    
    def test_strategy_pause_resume(self):
        """Test strategy pause and resume."""
        strategy = Strategy(
            name="Test Strategy",
            symbol=Symbol("BTC_USDT"),
            peak_price=Money(Decimal("50000")),
            capital=Money(Decimal("1000")),
            step_percentage=Percentage(Decimal("2")),
            range_percentage=Percentage(Decimal("20")),
            tp_percentage=Percentage(Decimal("1"))
        )
        
        strategy.activate()
        strategy.pause()
        
        assert strategy.status == StrategyStatus.PAUSED
        
        strategy.resume()
        
        assert strategy.status == StrategyStatus.ACTIVE
    
    def test_strategy_stop(self):
        """Test strategy stop."""
        strategy = Strategy(
            name="Test Strategy",
            symbol=Symbol("BTC_USDT"),
            peak_price=Money(Decimal("50000")),
            capital=Money(Decimal("1000")),
            step_percentage=Percentage(Decimal("2")),
            range_percentage=Percentage(Decimal("20")),
            tp_percentage=Percentage(Decimal("1"))
        )
        
        strategy.activate()
        strategy.stop()
        
        assert strategy.status == StrategyStatus.STOPPED
        assert strategy.stopped_at is not None

# tests/unit/core/domain/test_grid_order.py
import pytest
from decimal import Decimal
from app.core.domain.entities.grid_order import GridOrder, OrderStatus, OrderSide
from app.core.domain.value_objects import Money, Price

class TestGridOrder:
    """Test GridOrder domain entity."""
    
    def test_create_grid_order(self):
        """Test creating a grid order."""
        order = GridOrder(
            strategy_id="strategy-123",
            level_index=0,
            level_price=Price(Decimal("50000")),
            allocated_amount=Money(Decimal("100")),
            quantity=Decimal("0.002")
        )
        
        assert order.strategy_id == "strategy-123"
        assert order.level_index == 0
        assert order.level_price.amount == Decimal("50000")
        assert order.allocated_amount.amount == Decimal("100")
        assert order.quantity == Decimal("0.002")
        assert order.buy_status == OrderStatus.PENDING
        assert order.tp_status == OrderStatus.IDLE
    
    def test_fill_buy_order(self):
        """Test filling a buy order."""
        order = GridOrder(
            strategy_id="strategy-123",
            level_index=0,
            level_price=Price(Decimal("50000")),
            allocated_amount=Money(Decimal("100")),
            quantity=Decimal("0.002")
        )
        
        order.fill_buy_order(
            order_id="buy-order-123",
            filled_quantity=Decimal("0.002"),
            average_price=Price(Decimal("49950"))
        )
        
        assert order.buy_status == OrderStatus.FILLED
        assert order.buy_order_id == "buy-order-123"
        assert order.buy_filled_quantity == Decimal("0.002")
        assert order.buy_average_price.amount == Decimal("49950")
    
    def test_place_take_profit(self):
        """Test placing take profit order."""
        order = GridOrder(
            strategy_id="strategy-123",
            level_index=0,
            level_price=Price(Decimal("50000")),
            allocated_amount=Money(Decimal("100")),
            quantity=Decimal("0.002")
        )
        
        # Fill buy order first
        order.fill_buy_order(
            order_id="buy-order-123",
            filled_quantity=Decimal("0.002"),
            average_price=Price(Decimal("49950"))
        )
        
        # Place take profit
        tp_price = Price(Decimal("50449.5"))  # 1% profit
        order.place_take_profit("tp-order-123", tp_price)
        
        assert order.tp_status == OrderStatus.PENDING
        assert order.tp_order_id == "tp-order-123"
        assert order.tp_price.amount == Decimal("50449.5")
    
    def test_complete_cycle(self):
        """Test completing a full trading cycle."""
        order = GridOrder(
            strategy_id="strategy-123",
            level_index=0,
            level_price=Price(Decimal("50000")),
            allocated_amount=Money(Decimal("100")),
            quantity=Decimal("0.002")
        )
        
        # Fill buy order
        order.fill_buy_order(
            order_id="buy-order-123",
            filled_quantity=Decimal("0.002"),
            average_price=Price(Decimal("49950"))
        )
        
        # Place and fill take profit
        tp_price = Price(Decimal("50449.5"))
        order.place_take_profit("tp-order-123", tp_price)
        order.fill_take_profit(Decimal("0.002"), tp_price)
        
        assert order.tp_status == OrderStatus.FILLED
        assert order.cycles_completed == 1
        
        # Reset for next cycle
        order.reset_for_next_cycle()
        
        assert order.buy_status == OrderStatus.PENDING
        assert order.tp_status == OrderStatus.IDLE
        assert order.buy_order_id is None
        assert order.tp_order_id is None

# tests/unit/core/application/test_grid_calculator.py
import pytest
from decimal import Decimal
from app.core.application.services.grid_calculator import GridCalculator
from app.core.domain.value_objects import Money, Price, Percentage, Symbol

class TestGridCalculator:
    """Test GridCalculator service."""
    
    def test_calculate_grid_levels(self):
        """Test calculating grid levels."""
        calculator = GridCalculator()
        
        result = calculator.calculate_grid(
            peak_price=Price(Decimal("50000")),
            step_percentage=Percentage(Decimal("2")),
            range_percentage=Percentage(Decimal("10")),
            capital=Money(Decimal("1000")),
            symbol=Symbol("BTC_USDT")
        )
        
        # Should have 6 levels (0%, 2%, 4%, 6%, 8%, 10%)
        assert len(result.levels) == 6
        
        # Check first level (0% - peak price)
        first_level = result.levels[0]
        assert first_level.index == 0
        assert first_level.price.amount == Decimal("50000")
        assert first_level.allocated_amount.amount == Decimal("166.67")  # 1000/6 rounded
        
        # Check last level (10% down)
        last_level = result.levels[-1]
        assert last_level.index == 5
        assert last_level.price.amount == Decimal("45000")  # 50000 * 0.9
        
        # Check total allocation
        total_allocated = sum(level.allocated_amount.amount for level in result.levels)
        assert abs(total_allocated - Decimal("1000")) < Decimal("0.01")
    
    def test_calculate_take_profit_price(self):
        """Test calculating take profit price."""
        calculator = GridCalculator()
        
        entry_price = Price(Decimal("49000"))
        tp_percentage = Percentage(Decimal("1.5"))
        
        tp_price = calculator.calculate_take_profit_price(entry_price, tp_percentage)
        
        expected_tp = Decimal("49000") * (1 + Decimal("1.5") / 100)
        assert tp_price.amount == expected_tp
    
    def test_calculate_quantity_with_precision(self):
        """Test quantity calculation with exchange precision."""
        calculator = GridCalculator()
        
        allocated_amount = Money(Decimal("100"))
        price = Price(Decimal("49750.25"))
        quantity_precision = 6
        
        quantity = calculator.calculate_quantity(
            allocated_amount, price, quantity_precision
        )
        
        # Should be rounded down to 6 decimal places
        expected_quantity = Decimal("100") / Decimal("49750.25")
        expected_quantity = expected_quantity.quantize(Decimal("0.000001"))
        
        assert quantity == expected_quantity
    
    def test_invalid_grid_parameters(self):
        """Test validation of invalid grid parameters."""
        calculator = GridCalculator()
        
        with pytest.raises(ValueError, match="Range percentage must be greater than step percentage"):
            calculator.calculate_grid(
                peak_price=Price(Decimal("50000")),
                step_percentage=Percentage(Decimal("10")),
                range_percentage=Percentage(Decimal("5")),  # Invalid
                capital=Money(Decimal("1000")),
                symbol=Symbol("BTC_USDT")
            )
    
    def test_minimum_capital_validation(self):
        """Test minimum capital validation."""
        calculator = GridCalculator()
        
        with pytest.raises(ValueError, match="Insufficient capital"):
            calculator.calculate_grid(
                peak_price=Price(Decimal("50000")),
                step_percentage=Percentage(Decimal("2")),
                range_percentage=Percentage(Decimal("10")),
                capital=Money(Decimal("1")),  # Too small
                symbol=Symbol("BTC_USDT")
            )

# tests/unit/core/application/test_pnl_service.py
import pytest
from decimal import Decimal
from datetime import datetime
from app.core.application.services.pnl_service import PnLService
from app.core.domain.entities.fill import Fill, FillSide
from app.core.domain.value_objects import Money, Price

class TestPnLService:
    """Test PnL calculation service."""
    
    def test_calculate_realized_pnl(self):
        """Test realized PnL calculation."""
        pnl_service = PnLService()
        
        # Create buy and sell fills
        buy_fill = Fill(
            order_id="buy-123",
            strategy_id="strategy-123",
            grid_order_id="grid-123",
            side=FillSide.BUY,
            price=Price(Decimal("49000")),
            quantity=Decimal("0.002"),
            fee=Money(Decimal("0.098")),
            timestamp=datetime.utcnow()
        )
        
        sell_fill = Fill(
            order_id="sell-123",
            strategy_id="strategy-123",
            grid_order_id="grid-123",
            side=FillSide.SELL,
            price=Price(Decimal("49490")),
            quantity=Decimal("0.002"),
            fee=Money(Decimal("0.099")),
            timestamp=datetime.utcnow()
        )
        
        pnl = pnl_service.calculate_realized_pnl([buy_fill, sell_fill])
        
        # PnL = (sell_price - buy_price) * quantity - total_fees
        # PnL = (49490 - 49000) * 0.002 - (0.098 + 0.099)
        # PnL = 0.98 - 0.197 = 0.783
        expected_pnl = Money(Decimal("0.783"))
        
        assert abs(pnl.amount - expected_pnl.amount) < Decimal("0.001")
    
    def test_calculate_unrealized_pnl(self):
        """Test unrealized PnL calculation."""
        pnl_service = PnLService()
        
        buy_fill = Fill(
            order_id="buy-123",
            strategy_id="strategy-123",
            grid_order_id="grid-123",
            side=FillSide.BUY,
            price=Price(Decimal("49000")),
            quantity=Decimal("0.002"),
            fee=Money(Decimal("0.098")),
            timestamp=datetime.utcnow()
        )
        
        current_price = Price(Decimal("50000"))
        
        unrealized_pnl = pnl_service.calculate_unrealized_pnl(
            [buy_fill], current_price
        )
        
        # Unrealized PnL = (current_price - buy_price) * quantity - fees
        # Unrealized PnL = (50000 - 49000) * 0.002 - 0.098
        # Unrealized PnL = 2.0 - 0.098 = 1.902
        expected_pnl = Money(Decimal("1.902"))
        
        assert abs(unrealized_pnl.amount - expected_pnl.amount) < Decimal("0.001")
    
    def test_calculate_strategy_performance(self):
        """Test strategy performance calculation."""
        pnl_service = PnLService()
        
        fills = [
            Fill(
                order_id="buy-1",
                strategy_id="strategy-123",
                grid_order_id="grid-1",
                side=FillSide.BUY,
                price=Price(Decimal("49000")),
                quantity=Decimal("0.002"),
                fee=Money(Decimal("0.098")),
                timestamp=datetime.utcnow()
            ),
            Fill(
                order_id="sell-1",
                strategy_id="strategy-123",
                grid_order_id="grid-1",
                side=FillSide.SELL,
                price=Price(Decimal("49490")),
                quantity=Decimal("0.002"),
                fee=Money(Decimal("0.099")),
                timestamp=datetime.utcnow()
            )
        ]
        
        capital = Money(Decimal("1000"))
        performance = pnl_service.calculate_strategy_performance(fills, capital)
        
        assert performance.total_pnl.amount == Decimal("0.783")
        assert performance.roi_percentage > Decimal("0")
        assert performance.total_fees.amount == Decimal("0.197")
        assert performance.number_of_trades == 1
```

## Integration Testing

### Strategy Workflow Tests

```python
# tests/integration/test_strategy_workflow.py
import pytest
import asyncio
from decimal import Decimal
from app.core.application.services.strategy_service import StrategyService
from app.core.application.services.grid_calculator import GridCalculator
from app.infrastructure.persistence.repositories.strategy_repository import StrategyRepository
from app.infrastructure.external.gate_io.exchange_client import GateIOClient

@pytest.mark.asyncio
class TestStrategyWorkflow:
    """Test complete strategy workflow integration."""
    
    async def test_create_and_activate_strategy(self, db_session, mock_exchange_client):
        """Test creating and activating a strategy."""
        # Setup
        strategy_repo = StrategyRepository(db_session)
        grid_calculator = GridCalculator()
        strategy_service = StrategyService(strategy_repo, grid_calculator, mock_exchange_client)
        
        # Create strategy
        strategy_data = {
            "name": "Test Integration Strategy",
            "symbol": "BTC_USDT",
            "peak_price": Decimal("50000"),
            "capital_usdt": Decimal("1000"),
            "step_pct": Decimal("2"),
            "range_pct": Decimal("10"),
            "tp_pct": Decimal("1")
        }
        
        strategy = await strategy_service.create_strategy(strategy_data)
        
        assert strategy.id is not None
        assert strategy.status == "draft"
        
        # Activate strategy
        await strategy_service.activate_strategy(strategy.id)
        
        # Verify strategy is active
        updated_strategy = await strategy_repo.get_by_id(strategy.id)
        assert updated_strategy.status == "active"
        assert updated_strategy.started_at is not None
        
        # Verify grid orders were created
        grid_orders = await strategy_repo.get_grid_orders(strategy.id)
        assert len(grid_orders) == 6  # 0%, 2%, 4%, 6%, 8%, 10%
        
        # Verify buy orders were placed on exchange
        assert mock_exchange_client.place_order.call_count == 6
    
    async def test_order_fill_and_take_profit_cycle(self, db_session, mock_exchange_client):
        """Test order fill and take profit cycle."""
        # Setup strategy with active grid orders
        strategy_repo = StrategyRepository(db_session)
        strategy_service = StrategyService(strategy_repo, GridCalculator(), mock_exchange_client)
        
        # Create and activate strategy
        strategy_data = {
            "name": "Test Cycle Strategy",
            "symbol": "BTC_USDT",
            "peak_price": Decimal("50000"),
            "capital_usdt": Decimal("1000"),
            "step_pct": Decimal("2"),
            "range_pct": Decimal("10"),
            "tp_pct": Decimal("1")
        }
        
        strategy = await strategy_service.create_strategy(strategy_data)
        await strategy_service.activate_strategy(strategy.id)
        
        # Simulate buy order fill
        grid_orders = await strategy_repo.get_grid_orders(strategy.id)
        first_order = grid_orders[0]
        
        fill_data = {
            "order_id": first_order.buy_order_id,
            "price": Decimal("49950"),
            "quantity": Decimal("0.002"),
            "fee": Decimal("0.1")
        }
        
        await strategy_service.handle_order_fill(fill_data)
        
        # Verify take profit order was placed
        updated_order = await strategy_repo.get_grid_order(first_order.id)
        assert updated_order.buy_status == "filled"
        assert updated_order.tp_status == "pending"
        assert updated_order.tp_order_id is not None
        
        # Simulate take profit fill
        tp_fill_data = {
            "order_id": updated_order.tp_order_id,
            "price": Decimal("50449.5"),
            "quantity": Decimal("0.002"),
            "fee": Decimal("0.1")
        }
        
        await strategy_service.handle_order_fill(tp_fill_data)
        
        # Verify cycle completion and renewal
        final_order = await strategy_repo.get_grid_order(first_order.id)
        assert final_order.tp_status == "filled"
        assert final_order.cycles_completed == 1
        assert final_order.buy_status == "pending"  # Renewed for next cycle
        
        # Verify new buy order was placed
        assert mock_exchange_client.place_order.call_count > 6  # Original 6 + 1 renewal

# tests/integration/test_database_integration.py
import pytest
from decimal import Decimal
from datetime import datetime
from app.infrastructure.persistence.models import Strategy, GridOrder, Fill
from app.infrastructure.persistence.repositories.strategy_repository import StrategyRepository

@pytest.mark.asyncio
class TestDatabaseIntegration:
    """Test database integration and repository operations."""
    
    async def test_strategy_crud_operations(self, db_session):
        """Test strategy CRUD operations."""
        repo = StrategyRepository(db_session)
        
        # Create
        strategy_data = {
            "name": "Test DB Strategy",
            "symbol": "BTC_USDT",
            "peak_price": Decimal("50000"),
            "capital_usdt": Decimal("1000"),
            "step_pct": Decimal("2"),
            "range_pct": Decimal("10"),
            "tp_pct": Decimal("1"),
            "status": "draft"
        }
        
        strategy = await repo.create(strategy_data)
        assert strategy.id is not None
        
        # Read
        retrieved_strategy = await repo.get_by_id(strategy.id)
        assert retrieved_strategy.name == "Test DB Strategy"
        assert retrieved_strategy.symbol == "BTC_USDT"
        
        # Update
        update_data = {"status": "active", "started_at": datetime.utcnow()}
        updated_strategy = await repo.update(strategy.id, update_data)
        assert updated_strategy.status == "active"
        assert updated_strategy.started_at is not None
        
        # List
        strategies = await repo.list_strategies()
        assert len(strategies) >= 1
        assert any(s.id == strategy.id for s in strategies)
        
        # Delete
        await repo.delete(strategy.id)
        deleted_strategy = await repo.get_by_id(strategy.id)
        assert deleted_strategy is None
    
    async def test_grid_order_operations(self, db_session):
        """Test grid order operations."""
        repo = StrategyRepository(db_session)
        
        # Create strategy first
        strategy = await repo.create({
            "name": "Test Grid Strategy",
            "symbol": "BTC_USDT",
            "peak_price": Decimal("50000"),
            "capital_usdt": Decimal("1000"),
            "step_pct": Decimal("2"),
            "range_pct": Decimal("10"),
            "tp_pct": Decimal("1"),
            "status": "draft"
        })
        
        # Create grid orders
        grid_order_data = {
            "strategy_id": strategy.id,
            "level_index": 0,
            "level_price": Decimal("50000"),
            "allocated_usdt": Decimal("166.67"),
            "qty": Decimal("0.003334"),
            "buy_status": "pending"
        }
        
        grid_order = await repo.create_grid_order(grid_order_data)
        assert grid_order.id is not None
        
        # Update order status
        await repo.update_grid_order(grid_order.id, {
            "buy_status": "filled",
            "buy_order_id": "exchange-order-123",
            "buy_filled_qty": Decimal("0.003334"),
            "buy_avg_price": Decimal("49950")
        })
        
        # Verify update
        updated_order = await repo.get_grid_order(grid_order.id)
        assert updated_order.buy_status == "filled"
        assert updated_order.buy_order_id == "exchange-order-123"
    
    async def test_fill_recording(self, db_session):
        """Test fill recording and retrieval."""
        repo = StrategyRepository(db_session)
        
        # Create strategy and grid order
        strategy = await repo.create({
            "name": "Test Fill Strategy",
            "symbol": "BTC_USDT",
            "peak_price": Decimal("50000"),
            "capital_usdt": Decimal("1000"),
            "step_pct": Decimal("2"),
            "range_pct": Decimal("10"),
            "tp_pct": Decimal("1"),
            "status": "active"
        })
        
        grid_order = await repo.create_grid_order({
            "strategy_id": strategy.id,
            "level_index": 0,
            "level_price": Decimal("50000"),
            "allocated_usdt": Decimal("166.67"),
            "qty": Decimal("0.003334"),
            "buy_status": "pending"
        })
        
        # Record fill
        fill_data = {
            "exchange_order_id": "exchange-123",
            "strategy_id": strategy.id,
            "grid_order_id": grid_order.id,
            "side": "buy",
            "price": Decimal("49950"),
            "qty": Decimal("0.003334"),
            "fee": Decimal("0.1"),
            "fee_asset": "USDT",
            "timestamp": datetime.utcnow()
        }
        
        fill = await repo.record_fill(fill_data)
        assert fill.id is not None
        
        # Retrieve fills
        fills = await repo.get_strategy_fills(strategy.id)
        assert len(fills) == 1
        assert fills[0].side == "buy"
        assert fills[0].price == Decimal("49950")
```

## End-to-End Testing

### Complete Trading Flow Tests

```python
# tests/e2e/test_complete_trading_flow.py
import pytest
import asyncio
from decimal import Decimal
from app.main import app
from fastapi.testclient import TestClient
from app.infrastructure.external.gate_io.websocket_client import WebSocketClient

@pytest.mark.e2e
class TestCompleteTradingFlow:
    """Test complete trading flow from API to exchange."""
    
    def test_strategy_creation_to_execution(self, test_client, mock_exchange):
        """Test complete flow from strategy creation to order execution."""
        # 1. Create strategy via API
        strategy_data = {
            "name": "E2E Test Strategy",
            "symbol": "BTC_USDT",
            "peak_price": "50000",
            "capital_usdt": "1000",
            "step_pct": "2",
            "range_pct": "10",
            "tp_pct": "1"
        }
        
        response = test_client.post("/api/v1/strategies", json=strategy_data)
        assert response.status_code == 201
        
        strategy = response.json()
        strategy_id = strategy["id"]
        
        # 2. Verify grid calculation
        grid_response = test_client.get(f"/api/v1/strategies/{strategy_id}/grid")
        assert grid_response.status_code == 200
        
        grid_data = grid_response.json()
        assert len(grid_data["levels"]) == 6
        
        # 3. Activate strategy
        activate_response = test_client.post(f"/api/v1/strategies/{strategy_id}/activate")
        assert activate_response.status_code == 200
        
        # 4. Verify orders were placed on exchange
        assert mock_exchange.orders_placed == 6
        
        # 5. Simulate market movement and order fills
        # This would typically involve WebSocket message simulation
        
        # 6. Verify strategy statistics
        stats_response = test_client.get(f"/api/v1/stats/strategy/{strategy_id}")
        assert stats_response.status_code == 200
    
    def test_websocket_real_time_updates(self, websocket_client):
        """Test real-time updates via WebSocket."""
        # Connect to WebSocket
        with websocket_client.websocket_connect("/ws/stream") as websocket:
            # Subscribe to strategy updates
            websocket.send_json({
                "action": "subscribe",
                "channel": "strategy_updates",
                "strategy_id": "test-strategy-123"
            })
            
            # Simulate order fill event
            # This would trigger real-time update
            
            # Receive update
            data = websocket.receive_json()
            assert data["type"] == "order_fill"
            assert "strategy_id" in data
            assert "grid_order_id" in data

# tests/e2e/test_web_interface.py
import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

@pytest.mark.e2e
@pytest.mark.selenium
class TestWebInterface:
    """Test web interface end-to-end functionality."""
    
    def test_strategy_creation_workflow(self, selenium_driver):
        """Test strategy creation through web interface."""
        driver = selenium_driver
        
        # Navigate to strategy creator
        driver.get("http://localhost:8000/strategies/create")
        
        # Fill strategy form
        driver.find_element(By.ID, "strategy-name").send_keys("Selenium Test Strategy")
        driver.find_element(By.ID, "symbol").send_keys("BTC_USDT")
        driver.find_element(By.ID, "peak-price").send_keys("50000")
        driver.find_element(By.ID, "capital").send_keys("1000")
        driver.find_element(By.ID, "step-pct").send_keys("2")
        driver.find_element(By.ID, "range-pct").send_keys("10")
        driver.find_element(By.ID, "tp-pct").send_keys("1")
        
        # Calculate grid
        driver.find_element(By.ID, "calculate-grid").click()
        
        # Wait for grid table to load
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, "grid-table"))
        )
        
        # Verify grid levels
        grid_rows = driver.find_elements(By.CSS_SELECTOR, "#grid-table tbody tr")
        assert len(grid_rows) == 6
        
        # Save strategy
        driver.find_element(By.ID, "save-strategy").click()
        
        # Verify redirect to strategy list
        WebDriverWait(driver, 10).until(
            EC.url_contains("/strategies")
        )
        
        # Verify strategy appears in list
        strategy_cards = driver.find_elements(By.CSS_SELECTOR, ".strategy-card")
        assert len(strategy_cards) >= 1
    
    def test_dashboard_real_time_updates(self, selenium_driver):
        """Test dashboard real-time updates."""
        driver = selenium_driver
        
        # Navigate to dashboard
        driver.get("http://localhost:8000/dashboard")
        
        # Wait for initial load
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, "dashboard-stats"))
        )
        
        # Get initial values
        initial_pnl = driver.find_element(By.ID, "total-pnl").text
        
        # Simulate order fill (this would be done via API or WebSocket)
        # In real test, this would trigger actual market data
        
        # Wait for update (WebSocket should update the values)
        WebDriverWait(driver, 30).until(
            lambda d: d.find_element(By.ID, "total-pnl").text != initial_pnl
        )
        
        # Verify update occurred
        updated_pnl = driver.find_element(By.ID, "total-pnl").text
        assert updated_pnl != initial_pnl
```

## Performance Testing

### Load Testing

```python
# tests/performance/test_load_testing.py
import asyncio
import time
from concurrent.futures import ThreadPoolExecutor
import requests
import pytest
from statistics import mean, median

class TestLoadTesting:
    """Load testing for API endpoints."""
    
    def test_api_endpoint_load(self):
        """Test API endpoint under load."""
        base_url = "http://localhost:8000"
        endpoint = "/api/v1/strategies"
        
        def make_request():
            start_time = time.time()
            response = requests.get(f"{base_url}{endpoint}")
            end_time = time.time()
            
            return {
                "status_code": response.status_code,
                "response_time": end_time - start_time,
                "success": response.status_code == 200
            }
        
        # Simulate 100 concurrent requests
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(make_request) for _ in range(100)]
            results = [future.result() for future in futures]
        
        # Analyze results
        response_times = [r["response_time"] for r in results]
        success_rate = sum(1 for r in results if r["success"]) / len(results)
        
        # Assertions
        assert success_rate >= 0.95  # 95% success rate
        assert mean(response_times) < 1.0  # Average response time < 1s
        assert max(response_times) < 5.0  # Max response time < 5s
        
        print(f"Success rate: {success_rate:.2%}")
        print(f"Average response time: {mean(response_times):.3f}s")
        print(f"Median response time: {median(response_times):.3f}s")
        print(f"Max response time: {max(response_times):.3f}s")
    
    def test_websocket_connection_load(self):
        """Test WebSocket connections under load."""
        import websocket
        import threading
        
        def create_websocket_connection():
            ws = websocket.WebSocket()
            try:
                ws.connect("ws://localhost:8000/ws/stream")
                ws.send('{"action": "subscribe", "channel": "market_data"}')
                
                # Keep connection alive for 30 seconds
                start_time = time.time()
                while time.time() - start_time < 30:
                    try:
                        message = ws.recv()
                        if message:
                            continue
                    except:
                        break
                
                ws.close()
                return True
            except Exception as e:
                print(f"WebSocket connection failed: {e}")
                return False
        
        # Create 50 concurrent WebSocket connections
        threads = []
        results = []
        
        def worker():
            result = create_websocket_connection()
            results.append(result)
        
        for _ in range(50):
            thread = threading.Thread(target=worker)
            threads.append(thread)
            thread.start()
        
        # Wait for all connections to complete
        for thread in threads:
            thread.join()
        
        success_rate = sum(results) / len(results)
        assert success_rate >= 0.90  # 90% success rate for WebSocket connections

# tests/performance/test_benchmark.py
import pytest
import time
from decimal import Decimal
from app.core.application.services.grid_calculator import GridCalculator
from app.core.application.services.pnl_service import PnLService

class TestBenchmark:
    """Benchmark critical application components."""
    
    def test_grid_calculation_performance(self):
        """Benchmark grid calculation performance."""
        calculator = GridCalculator()
        
        # Test data
        test_cases = [
            {
                "peak_price": Decimal("50000"),
                "step_pct": Decimal("1"),
                "range_pct": Decimal("50"),  # 50 levels
                "capital": Decimal("10000")
            },
            {
                "peak_price": Decimal("50000"),
                "step_pct": Decimal("0.5"),
                "range_pct": Decimal("50"),  # 100 levels
                "capital": Decimal("10000")
            }
        ]
        
        for test_case in test_cases:
            start_time = time.time()
            
            # Run calculation 1000 times
            for _ in range(1000):
                result = calculator.calculate_grid(
                    peak_price=test_case["peak_price"],
                    step_percentage=test_case["step_pct"],
                    range_percentage=test_case["range_pct"],
                    capital=test_case["capital"],
                    symbol="BTC_USDT"
                )
            
            end_time = time.time()
            avg_time = (end_time - start_time) / 1000
            
            print(f"Grid calculation ({len(result.levels)} levels): {avg_time:.6f}s avg")
            
            # Should complete in less than 1ms on average
            assert avg_time < 0.001
    
    def test_pnl_calculation_performance(self):
        """Benchmark PnL calculation performance."""
        pnl_service = PnLService()
        
        # Create test fills
        fills = []
        for i in range(1000):
            fills.extend([
                # Buy fill
                {
                    "side": "buy",
                    "price": Decimal("49000") + i,
                    "quantity": Decimal("0.001"),
                    "fee": Decimal("0.049")
                },
                # Sell fill
                {
                    "side": "sell",
                    "price": Decimal("49490") + i,
                    "quantity": Decimal("0.001"),
                    "fee": Decimal("0.049")
                }
            ])
        
        start_time = time.time()
        
        # Calculate PnL for all fills
        total_pnl = pnl_service.calculate_total_pnl(fills)
        
        end_time = time.time()
        calculation_time = end_time - start_time
        
        print(f"PnL calculation for {len(fills)} fills: {calculation_time:.6f}s")
        
        # Should complete in less than 100ms for 2000 fills
        assert calculation_time < 0.1
```

## Test Configuration

### Pytest Configuration

```python
# conftest.py
import pytest
import asyncio
from decimal import Decimal
from unittest.mock import Mock, AsyncMock
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient
from app.main import app
from app.infrastructure.persistence.database import Base
from app.infrastructure.external.gate_io.exchange_client import GateIOClient

# Database fixtures
@pytest.fixture(scope="session")
def test_engine():
    """Create test database engine."""
    engine = create_engine("sqlite:///test.db", echo=False)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)

@pytest.fixture
def db_session(test_engine):
    """Create database session for testing."""
    Session = sessionmaker(bind=test_engine)
    session = Session()
    yield session
    session.rollback()
    session.close()

# API fixtures
@pytest.fixture
def test_client():
    """Create test client for API testing."""
    return TestClient(app)

# Mock fixtures
@pytest.fixture
def mock_exchange_client():
    """Mock exchange client."""
    mock = Mock(spec=GateIOClient)
    mock.place_order = AsyncMock(return_value={"order_id": "mock-order-123"})
    mock.cancel_order = AsyncMock(return_value={"status": "cancelled"})
    mock.get_order = AsyncMock(return_value={"status": "filled"})
    mock.get_balance = AsyncMock(return_value={"available": Decimal("10000")})
    return mock

@pytest.fixture
def mock_websocket_client():
    """Mock WebSocket client."""
    mock = Mock()
    mock.connect = AsyncMock()
    mock.subscribe = AsyncMock()
    mock.disconnect = AsyncMock()
    return mock

# Selenium fixtures
@pytest.fixture(scope="session")
def selenium_driver():
    """Create Selenium WebDriver for E2E testing."""
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    
    driver = webdriver.Chrome(options=options)
    yield driver
    driver.quit()

# Event loop fixture for async tests
@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async testing."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()

# Test data fixtures
@pytest.fixture
def sample_strategy_data():
    """Sample strategy data for testing."""
    return {
        "name": "Test Strategy",
        "symbol": "BTC_USDT",
        "peak_price": Decimal("50000"),
        "capital_usdt": Decimal("1000"),
        "step_pct": Decimal("2"),
        "range_pct": Decimal("10"),
        "tp_pct": Decimal("1"),
        "leverage": 1
    }

@pytest.fixture
def sample_market_data():
    """Sample market data for testing."""
    return {
        "symbol": "BTC_USDT",
        "price": Decimal("49500"),
        "volume": Decimal("1000000"),
        "timestamp": 1640995200
    }
```

### Test Environment Configuration

```python
# tests/config.py
import os
from pathlib import Path

# Test environment settings
TEST_DATABASE_URL = "sqlite:///test.db"
TEST_REDIS_URL = "redis://localhost:6379/1"
TEST_LOG_LEVEL = "DEBUG"

# Exchange API settings (use testnet/sandbox)
GATE_IO_TEST_API_KEY = os.getenv("GATE_IO_TEST_API_KEY", "test-key")
GATE_IO_TEST_SECRET = os.getenv("GATE_IO_TEST_SECRET", "test-secret")
GATE_IO_TEST_BASE_URL = "https://fx-api-testnet.gateio.ws"

# Test data paths
TEST_DATA_DIR = Path(__file__).parent / "fixtures"
MOCK_DATA_DIR = Path(__file__).parent / "mocks"

# Performance test thresholds
PERFORMANCE_THRESHOLDS = {
    "api_response_time": 1.0,  # seconds
    "grid_calculation_time": 0.001,  # seconds
    "pnl_calculation_time": 0.1,  # seconds
    "websocket_connection_time": 5.0,  # seconds
}

# Load test configuration
LOAD_TEST_CONFIG = {
    "concurrent_users": 100,
    "test_duration": 300,  # seconds
    "ramp_up_time": 60,  # seconds
    "success_rate_threshold": 0.95,
}
```

## Continuous Integration

### GitHub Actions Workflow

```yaml
# .github/workflows/test.yml
name: Test Suite

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    
    services:
      redis:
        image: redis:7
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
        ports:
          - 6379:6379
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -e ".[dev]"
    
    - name: Run linting
      run: |
        black --check .
        flake8 .
        mypy .
        bandit -r app/
    
    - name: Run unit tests
      run: |
        pytest tests/unit/ -v --cov=app --cov-report=xml
    
    - name: Run integration tests
      run: |
        pytest tests/integration/ -v
    
    - name: Run performance tests
      run: |
        pytest tests/performance/ -v --benchmark-only
    
    - name: Upload coverage to Codecov
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml
        fail_ci_if_error: true

  e2e-test:
    runs-on: ubuntu-latest
    needs: test
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -e ".[dev]"
    
    - name: Start application
      run: |
        uvicorn app.main:app --host 0.0.0.0 --port 8000 &
        sleep 10
    
    - name: Run E2E tests
      run: |
        pytest tests/e2e/ -v --maxfail=1
```

## Test Reporting

### Coverage Reports

```python
# pytest.ini
[tool:pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = 
    --strict-markers
    --strict-config
    --verbose
    --cov=app
    --cov-report=term-missing
    --cov-report=html:htmlcov
    --cov-report=xml
    --cov-fail-under=80
markers =
    unit: Unit tests
    integration: Integration tests
    e2e: End-to-end tests
    performance: Performance tests
    selenium: Selenium-based tests
    slow: Slow running tests
```

### Test Documentation

```python
# tests/README.md
# Test Suite Documentation

## Running Tests

### All Tests
```bash
pytest
```

### Specific Test Types
```bash
# Unit tests only
pytest tests/unit/

# Integration tests only
pytest tests/integration/

# E2E tests only
pytest tests/e2e/

# Performance tests only
pytest tests/performance/
```

### Test Markers
```bash
# Run only fast tests
pytest -m "not slow"

# Run only unit tests
pytest -m unit

# Run performance benchmarks
pytest -m performance --benchmark-only
```

### Coverage Reports
```bash
# Generate HTML coverage report
pytest --cov=app --cov-report=html

# View coverage report
open htmlcov/index.html
```

## Best Practices Summary

1. **Write tests first** (TDD approach)
2. **Keep tests independent** and isolated
3. **Use descriptive test names** that explain the scenario
4. **Mock external dependencies** in unit tests
5. **Test both happy path and edge cases**
6. **Maintain high test coverage** (80%+ target)
7. **Run tests frequently** during development
8. **Use fixtures** to reduce code duplication
9. **Test performance** critical components
10. **Document test scenarios** and expected behaviors

This comprehensive testing strategy ensures the reliability, performance, and maintainability of the Grid Futures Trader application.