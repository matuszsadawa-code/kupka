# Development Guide

## Development Environment Setup

### Prerequisites

- Python 3.11+ installed
- Git for version control
- Code editor (VS Code recommended)
- PostgreSQL (optional, for production-like testing)
- Redis (optional, for caching)

### Initial Setup

```bash
# Clone repository
git clone https://github.com/your-username/grid-futures-trader.git
cd grid-futures-trader

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

# Install development dependencies
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install

# Copy environment template
cp .env.example .env.dev

# Initialize database
python -m alembic upgrade head
```

### Development Dependencies

The development environment includes additional tools for code quality and testing:

```toml
[project.optional-dependencies]
dev = [
    # Code formatting and linting
    "black>=23.0.0",
    "isort>=5.12.0",
    "flake8>=6.0.0",
    "mypy>=1.5.0",
    "bandit>=1.7.5",
    
    # Testing
    "pytest>=7.4.0",
    "pytest-asyncio>=0.21.0",
    "pytest-cov>=4.1.0",
    "pytest-mock>=3.11.0",
    "httpx>=0.24.0",
    
    # Development tools
    "pre-commit>=3.3.0",
    "watchdog>=3.0.0",
    "python-dotenv>=1.0.0",
    
    # Documentation
    "mkdocs>=1.5.0",
    "mkdocs-material>=9.1.0",
    
    # Debugging
    "ipdb>=0.13.0",
    "rich>=13.0.0"
]
```

## Code Quality Standards

### Code Formatting

We use `black` for code formatting with the following configuration:

```toml
# pyproject.toml
[tool.black]
line-length = 88
target-version = ['py311']
include = '\.pyi?$'
extend-exclude = '''
/(
  # directories
  \.eggs
  | \.git
  | \.hg
  | \.mypy_cache
  | \.tox
  | \.venv
  | build
  | dist
)/
'''
```

### Import Sorting

We use `isort` for import organization:

```toml
# pyproject.toml
[tool.isort]
profile = "black"
multi_line_output = 3
line_length = 88
known_first_party = ["app"]
known_third_party = ["fastapi", "sqlalchemy", "pydantic"]
sections = ["FUTURE", "STDLIB", "THIRDPARTY", "FIRSTPARTY", "LOCALFOLDER"]
```

### Linting

We use `flake8` for code linting:

```ini
# .flake8
[flake8]
max-line-length = 88
extend-ignore = E203, E266, E501, W503
max-complexity = 10
select = B,C,E,F,W,T4,B9
```

### Type Checking

We use `mypy` for static type checking:

```toml
# pyproject.toml
[tool.mypy]
python_version = "3.11"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true
disallow_incomplete_defs = true
check_untyped_defs = true
disallow_untyped_decorators = true
no_implicit_optional = true
warn_redundant_casts = true
warn_unused_ignores = true
warn_no_return = true
warn_unreachable = true
strict_equality = true

[[tool.mypy.overrides]]
module = "tests.*"
disallow_untyped_defs = false
```

### Security Scanning

We use `bandit` for security vulnerability scanning:

```toml
# pyproject.toml
[tool.bandit]
exclude_dirs = ["tests", "venv", ".venv"]
skips = ["B101", "B601"]
```

## Development Workflow

### 1. Feature Development

```bash
# Create feature branch
git checkout -b feature/new-feature-name

# Make changes and commit
git add .
git commit -m "feat: add new feature description"

# Run quality checks
make lint
make test
make type-check

# Push and create pull request
git push origin feature/new-feature-name
```

### 2. Code Quality Checks

Run all quality checks before committing:

```bash
# Format code
black app/ tests/
isort app/ tests/

# Lint code
flake8 app/ tests/

# Type checking
mypy app/

# Security scan
bandit -r app/

# Run tests
pytest

# Or use make commands
make format
make lint
make type-check
make security
make test
```

### 3. Pre-commit Hooks

Pre-commit hooks automatically run quality checks:

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.4.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files

  - repo: https://github.com/psf/black
    rev: 23.7.0
    hooks:
      - id: black

  - repo: https://github.com/pycqa/isort
    rev: 5.12.0
    hooks:
      - id: isort

  - repo: https://github.com/pycqa/flake8
    rev: 6.0.0
    hooks:
      - id: flake8

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.5.1
    hooks:
      - id: mypy
        additional_dependencies: [types-all]
```

## Testing Strategy

### Test Structure

```
tests/
├── unit/                   # Unit tests
│   ├── core/
│   │   ├── test_grid_calculator.py
│   │   ├── test_strategy_service.py
│   │   └── test_order_lifecycle.py
│   ├── infrastructure/
│   │   ├── test_exchange_client.py
│   │   └── test_repositories.py
│   └── presentation/
│       ├── test_api_v1.py
│       └── test_websocket.py
├── integration/            # Integration tests
│   ├── test_database.py
│   ├── test_exchange_integration.py
│   └── test_strategy_workflow.py
├── e2e/                   # End-to-end tests
│   ├── test_strategy_lifecycle.py
│   └── test_trading_simulation.py
├── fixtures/              # Test data and fixtures
│   ├── strategies.json
│   ├── market_data.json
│   └── exchange_responses.json
└── conftest.py           # Pytest configuration
```

### Unit Testing

Example unit test for grid calculator:

```python
# tests/unit/core/test_grid_calculator.py
import pytest
from decimal import Decimal
from app.core.domain.services.grid_calculator import GridCalculatorService
from app.core.domain.value_objects import GridParams

class TestGridCalculator:
    def test_calculate_grid_levels(self):
        """Test basic grid calculation."""
        params = GridParams(
            peak_price=Decimal("50000"),
            capital_usdt=Decimal("1000"),
            step_pct=Decimal("2"),
            range_pct=Decimal("20"),
            tp_pct=Decimal("1.5")
        )
        
        calculator = GridCalculator()
        levels = calculator.calculate_grid(params)
        
        assert len(levels) == 11  # 0% to 20% in 2% steps
        assert levels[0].level_price == Decimal("50000")  # Peak price
        assert levels[1].level_price == Decimal("49000")  # 2% down
        assert levels[10].level_price == Decimal("40000")  # 20% down
        
        # Check capital allocation
        total_allocated = sum(level.allocated_usdt for level in levels)
        assert total_allocated == Decimal("1000")
    
    def test_invalid_parameters(self):
        """Test validation of invalid parameters."""
        with pytest.raises(ValueError):
            GridParams(
                peak_price=Decimal("0"),  # Invalid price
                capital_usdt=Decimal("1000"),
                step_pct=Decimal("2"),
                range_pct=Decimal("20"),
                tp_pct=Decimal("1.5")
            )
```

### Integration Testing

Example integration test for database operations:

```python
# tests/integration/test_database.py
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from app.infrastructure.persistence.repositories.strategy_repository import StrategyRepository
from app.core.domain.entities.strategy import Strategy

@pytest.mark.asyncio
async def test_strategy_crud_operations(db_session: AsyncSession):
    """Test strategy CRUD operations."""
    repo = StrategyRepository(db_session)
    
    # Create strategy
    strategy_data = {
        "name": "Test Strategy",
        "symbol": "BTC_USDT",
        "peak_price": Decimal("50000"),
        "capital_usdt": Decimal("1000"),
        "step_pct": Decimal("2"),
        "range_pct": Decimal("20"),
        "tp_pct": Decimal("1.5")
    }
    
    strategy = await repo.create(strategy_data)
    assert strategy.id is not None
    assert strategy.name == "Test Strategy"
    
    # Read strategy
    retrieved = await repo.get_by_id(strategy.id)
    assert retrieved.name == strategy.name
    
    # Update strategy
    await repo.update(strategy.id, {"name": "Updated Strategy"})
    updated = await repo.get_by_id(strategy.id)
    assert updated.name == "Updated Strategy"
    
    # Delete strategy
    await repo.delete(strategy.id)
    deleted = await repo.get_by_id(strategy.id)
    assert deleted is None
```

### End-to-End Testing

Example E2E test for strategy lifecycle:

```python
# tests/e2e/test_strategy_lifecycle.py
import pytest
from httpx import AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_complete_strategy_lifecycle():
    """Test complete strategy lifecycle from creation to execution."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Create strategy
        strategy_data = {
            "name": "E2E Test Strategy",
            "symbol": "BTC_USDT",
            "peak_price": 50000,
            "capital_usdt": 1000,
            "step_pct": 2,
            "range_pct": 20,
            "tp_pct": 1.5
        }
        
        response = await client.post("/api/v1/strategies", json=strategy_data)
        assert response.status_code == 201
        strategy = response.json()
        strategy_id = strategy["id"]
        
        # Get strategy details
        response = await client.get(f"/api/v1/strategies/{strategy_id}")
        assert response.status_code == 200
        
        # Activate strategy
        response = await client.post(f"/api/v1/strategies/{strategy_id}/activate")
        assert response.status_code == 200
        
        # Check strategy status
        response = await client.get(f"/api/v1/strategies/{strategy_id}")
        strategy = response.json()
        assert strategy["status"] == "active"
        
        # Pause strategy
        response = await client.post(f"/api/v1/strategies/{strategy_id}/pause")
        assert response.status_code == 200
        
        # Stop strategy
        response = await client.post(f"/api/v1/strategies/{strategy_id}/stop")
        assert response.status_code == 200
```

### Test Configuration

```python
# tests/conftest.py
import pytest
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.infrastructure.persistence.database import Base
from app.config.settings import get_settings

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture
async def db_session():
    """Create a test database session."""
    settings = get_settings()
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False
    )
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async_session = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    
    async with async_session() as session:
        yield session
    
    await engine.dispose()

@pytest.fixture
def mock_exchange_client():
    """Mock exchange client for testing."""
    from unittest.mock import Mock
    client = Mock()
    client.place_order.return_value = {"order_id": "test_order_123"}
    client.get_order_status.return_value = {"status": "filled"}
    return client
```

## Database Development

### Migrations

We use Alembic for database migrations:

```bash
# Create new migration
alembic revision --autogenerate -m "Add new table"

# Apply migrations
alembic upgrade head

# Downgrade migration
alembic downgrade -1

# Show migration history
alembic history

# Show current revision
alembic current
```

### Migration Example

```python
# migrations/versions/001_create_strategies_table.py
"""Create strategies table

Revision ID: 001
Revises: 
Create Date: 2024-01-01 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = '001'
down_revision = None
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        'strategies',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('symbol', sa.String(20), nullable=False),
        sa.Column('peak_price', sa.DECIMAL(20, 8), nullable=False),
        sa.Column('capital_usdt', sa.DECIMAL(20, 8), nullable=False),
        sa.Column('step_pct', sa.DECIMAL(5, 2), nullable=False),
        sa.Column('range_pct', sa.DECIMAL(5, 2), nullable=False),
        sa.Column('tp_pct', sa.DECIMAL(5, 2), nullable=False),
        sa.Column('leverage', sa.Integer(), nullable=False, default=1),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )

def downgrade() -> None:
    op.drop_table('strategies')
```

## API Development

### FastAPI Best Practices

1. **Use Pydantic models for request/response validation**
2. **Implement proper error handling**
3. **Add comprehensive documentation**
4. **Use dependency injection for services**
5. **Implement rate limiting**

### API Endpoint Example

```python
# app/presentation/api/v1/strategies.py
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from app.core.application.services.strategy_service import StrategyService
from app.presentation.api.v1.schemas.strategy import (
    StrategyCreate,
    StrategyResponse,
    StrategyUpdate
)
from app.presentation.api.dependencies import get_strategy_service

router = APIRouter(prefix="/strategies", tags=["strategies"])

@router.post(
    "/",
    response_model=StrategyResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create new strategy",
    description="Create a new grid trading strategy with specified parameters."
)
async def create_strategy(
    strategy_data: StrategyCreate,
    service: StrategyService = Depends(get_strategy_service)
) -> StrategyResponse:
    """
    Create a new grid trading strategy.
    
    - **name**: Unique strategy name
    - **symbol**: Trading pair (e.g., BTC_USDT)
    - **peak_price**: Starting price for grid
    - **capital_usdt**: Total capital allocation
    - **step_pct**: Percentage step between grid levels
    - **range_pct**: Total grid range percentage
    - **tp_pct**: Take profit percentage per level
    """
    try:
        strategy = await service.create_strategy(strategy_data)
        return StrategyResponse.from_orm(strategy)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create strategy"
        )
```

### Pydantic Schemas

```python
# app/presentation/api/v1/schemas/strategy.py
from pydantic import BaseModel, Field, validator
from decimal import Decimal
from datetime import datetime
from typing import Optional
from enum import Enum

class StrategyStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    STOPPED = "stopped"

class StrategyCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    symbol: str = Field(..., regex=r"^[A-Z]+_[A-Z]+$")
    peak_price: Decimal = Field(..., gt=0)
    capital_usdt: Decimal = Field(..., gt=0)
    step_pct: Decimal = Field(..., gt=0, le=10)
    range_pct: Decimal = Field(..., gt=0, le=50)
    tp_pct: Decimal = Field(..., gt=0, le=10)
    leverage: int = Field(1, ge=1, le=20)
    notes: Optional[str] = None
    
    @validator('range_pct')
    def range_must_be_multiple_of_step(cls, v, values):
        if 'step_pct' in values:
            if v % values['step_pct'] != 0:
                raise ValueError('Range must be multiple of step percentage')
        return v

class StrategyResponse(BaseModel):
    id: int
    name: str
    symbol: str
    peak_price: Decimal
    capital_usdt: Decimal
    step_pct: Decimal
    range_pct: Decimal
    tp_pct: Decimal
    leverage: int
    status: StrategyStatus
    created_at: datetime
    updated_at: datetime
    started_at: Optional[datetime]
    notes: Optional[str]
    
    class Config:
        orm_mode = True
```

## Frontend Development

### Template Structure

```
app/presentation/web/templates/
├── base.html                 # Base template
├── components/               # Reusable components
│   ├── navbar.html
│   ├── sidebar.html
│   ├── strategy_card.html
│   └── grid_table.html
├── pages/                   # Page templates
│   ├── dashboard.html
│   ├── strategies/
│   │   ├── list.html
│   │   ├── create.html
│   │   └── detail.html
│   └── stats.html
└── layouts/                 # Layout templates
    ├── main.html
    └── auth.html
```

### CSS/JavaScript Organization

```
app/presentation/web/static/
├── css/
│   ├── main.css            # Main styles
│   ├── components/         # Component styles
│   └── pages/              # Page-specific styles
├── js/
│   ├── main.js             # Main JavaScript
│   ├── components/         # Component scripts
│   ├── pages/              # Page-specific scripts
│   └── utils/              # Utility functions
└── assets/
    ├── images/
    ├── icons/
    └── fonts/
```

### Component Development

Example component for strategy card:

```html
<!-- templates/components/strategy_card.html -->
<div class="strategy-card" data-strategy-id="{{ strategy.id }}">
    <div class="strategy-header">
        <h3 class="strategy-name">{{ strategy.name }}</h3>
        <span class="strategy-status status-{{ strategy.status }}">
            {{ strategy.status.title() }}
        </span>
    </div>
    
    <div class="strategy-info">
        <div class="info-item">
            <label>Symbol:</label>
            <span>{{ strategy.symbol }}</span>
        </div>
        <div class="info-item">
            <label>Capital:</label>
            <span>${{ strategy.capital_usdt }}</span>
        </div>
        <div class="info-item">
            <label>PnL 24h:</label>
            <span class="pnl {{ 'positive' if strategy.pnl_24h > 0 else 'negative' }}">
                ${{ strategy.pnl_24h }}
            </span>
        </div>
    </div>
    
    <div class="strategy-actions">
        {% if strategy.status == 'draft' %}
            <button class="btn btn-primary" onclick="activateStrategy({{ strategy.id }})">
                Activate
            </button>
        {% elif strategy.status == 'active' %}
            <button class="btn btn-warning" onclick="pauseStrategy({{ strategy.id }})">
                Pause
            </button>
        {% elif strategy.status == 'paused' %}
            <button class="btn btn-primary" onclick="resumeStrategy({{ strategy.id }})">
                Resume
            </button>
        {% endif %}
        
        <button class="btn btn-secondary" onclick="viewStrategy({{ strategy.id }})">
            Details
        </button>
    </div>
</div>
```

## Debugging and Profiling

### Logging Configuration

```python
# app/infrastructure/config/logging.py
import logging
import sys
from pathlib import Path
from loguru import logger

def setup_logging(log_level: str = "INFO", log_file: str = "logs/app.log"):
    """Setup structured logging with loguru."""
    
    # Remove default handler
    logger.remove()
    
    # Console handler
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
               "<level>{level: <8}</level> | "
               "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
               "<level>{message}</level>",
        level=log_level,
        colorize=True
    )
    
    # File handler
    log_path = Path(log_file)
    log_path.parent.mkdir(exist_ok=True)
    
    logger.add(
        log_file,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
        level=log_level,
        rotation="10 MB",
        retention="30 days",
        compression="gz"
    )
    
    return logger
```

### Performance Profiling

```python
# scripts/profile_app.py
import cProfile
import pstats
from app.main import app

def profile_application():
    """Profile application performance."""
    profiler = cProfile.Profile()
    
    # Profile specific function
    profiler.enable()
    # Run your code here
    profiler.disable()
    
    # Save results
    profiler.dump_stats('profile_results.prof')
    
    # Print top functions
    stats = pstats.Stats('profile_results.prof')
    stats.sort_stats('cumulative')
    stats.print_stats(20)

if __name__ == "__main__":
    profile_application()
```

### Memory Profiling

```python
# scripts/memory_profile.py
from memory_profiler import profile
import psutil
import os

@profile
def memory_intensive_function():
    """Function to profile memory usage."""
    # Your code here
    pass

def get_memory_usage():
    """Get current memory usage."""
    process = psutil.Process(os.getpid())
    memory_info = process.memory_info()
    return {
        'rss': memory_info.rss / 1024 / 1024,  # MB
        'vms': memory_info.vms / 1024 / 1024,  # MB
        'percent': process.memory_percent()
    }
```

## Deployment

### Docker Development

```dockerfile
# Dockerfile.dev
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install -r requirements.txt

# Copy application code
COPY . .

# Install in development mode
RUN pip install -e ".[dev]"

# Expose port
EXPOSE 8000

# Development command
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
```

### Docker Compose for Development

```yaml
# docker-compose.dev.yml
version: '3.8'

services:
  app:
    build:
      context: .
      dockerfile: Dockerfile.dev
    ports:
      - "8000:8000"
    volumes:
      - .:/app
      - /app/.venv
    environment:
      - APP_ENV=development
      - DATABASE_URL=postgresql://postgres:password@db:5432/grid_trader_dev
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - db
      - redis

  db:
    image: postgres:15
    environment:
      POSTGRES_DB: grid_trader_dev
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: password
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

volumes:
  postgres_data:
```

## Makefile Commands

```makefile
# Makefile
.PHONY: help install dev test lint format type-check security clean

help:
	@echo "Available commands:"
	@echo "  install     Install production dependencies"
	@echo "  dev         Install development dependencies"
	@echo "  test        Run tests"
	@echo "  lint        Run linting"
	@echo "  format      Format code"
	@echo "  type-check  Run type checking"
	@echo "  security    Run security scan"
	@echo "  clean       Clean cache and build files"

install:
	pip install -e .

dev:
	pip install -e ".[dev]"
	pre-commit install

test:
	pytest tests/ -v --cov=app --cov-report=html

lint:
	flake8 app/ tests/
	black --check app/ tests/
	isort --check-only app/ tests/

format:
	black app/ tests/
	isort app/ tests/

type-check:
	mypy app/

security:
	bandit -r app/

clean:
	find . -type d -name "__pycache__" -delete
	find . -type f -name "*.pyc" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf build/ dist/ .coverage htmlcov/ .pytest_cache/ .mypy_cache/
```

## Contributing Guidelines

### Pull Request Process

1. **Fork the repository** and create a feature branch
2. **Write tests** for new functionality
3. **Ensure all tests pass** and code quality checks succeed
4. **Update documentation** as needed
5. **Submit pull request** with clear description

### Commit Message Format

We follow conventional commits:

```
type(scope): description

[optional body]

[optional footer]
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes
- `refactor`: Code refactoring
- `test`: Test changes
- `chore`: Build/tooling changes

Examples:
```
feat(api): add strategy creation endpoint
fix(grid): correct calculation for edge cases
docs(readme): update installation instructions
```

### Code Review Checklist

- [ ] Code follows style guidelines
- [ ] Tests are included and passing
- [ ] Documentation is updated
- [ ] No security vulnerabilities
- [ ] Performance impact considered
- [ ] Backward compatibility maintained
- [ ] Error handling implemented
- [ ] Logging added where appropriate

## Resources

### Documentation

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [Pydantic Documentation](https://pydantic-docs.helpmanual.io/)
- [Pytest Documentation](https://docs.pytest.org/)

### Tools

- [VS Code Python Extension](https://marketplace.visualstudio.com/items?itemName=ms-python.python)
- [Black Formatter](https://black.readthedocs.io/)
- [MyPy Type Checker](https://mypy.readthedocs.io/)
- [Pre-commit Hooks](https://pre-commit.com/)

### Community

- [Python Discord](https://discord.gg/python)
- [FastAPI Discord](https://discord.gg/VQjSZaeJmf)
- [Stack Overflow](https://stackoverflow.com/questions/tagged/python)