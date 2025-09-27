"""
Strategy application service - orchestrates use cases
"""
from datetime import datetime
from typing import List, Optional

from ...domain.entities.strategy import GridParameters, Strategy, StrategyStatus
from ...domain.events import StrategyActivated, StrategyPaused, StrategyStopped
from ...domain.repositories.strategy_repository import StrategyRepository
from ...domain.services.grid_calculator import (
    GridCalculationResult,
    GridCalculatorService,
)
from ..dto.strategy_dto import (
    CreateStrategyRequest,
    GridCalculationRequest,
    GridCalculationResponse,
    StrategyResponse,
    UpdateStrategyRequest,
)
from ..exceptions import (
    StrategyNotFoundError,
    StrategyStateError,
    StrategyValidationError,
)


class StrategyService:
    """
    Application service for strategy management

    Orchestrates domain services and repositories to implement use cases.
    """

    def __init__(
        self,
        strategy_repository: StrategyRepository,
        grid_calculator: GridCalculatorService,
    ):
        self.strategy_repository = strategy_repository
        self.grid_calculator = grid_calculator

    async def create_strategy(self, request: CreateStrategyRequest) -> StrategyResponse:
        """
        Create new strategy

        Args:
            request: Strategy creation request

        Returns:
            Created strategy response

        Raises:
            StrategyValidationError: If validation fails
        """

        # Check if strategy with same name exists
        existing = await self.strategy_repository.get_by_name(request.name)
        if existing:
            raise StrategyValidationError(
                f"Strategy with name '{request.name}' already exists"
            )

        # Create grid parameters
        grid_params = GridParameters(
            peak_price=request.peak_price,
            capital_usdt=request.capital_usdt,
            step_pct=request.step_pct,
            range_pct=request.range_pct,
            tp_pct=request.tp_pct,
        )

        # Validate grid parameters
        validation_errors = self.grid_calculator.validate_grid_parameters(grid_params)
        if validation_errors:
            raise StrategyValidationError(
                f"Grid validation failed: {', '.join(validation_errors)}"
            )

        # Create strategy entity
        strategy = Strategy(
            name=request.name,
            symbol=request.symbol,
            grid_params=grid_params,
            notes=request.notes,
        )

        # Save to repository
        saved_strategy = await self.strategy_repository.save(strategy)

        return self._strategy_to_response(saved_strategy)

    async def get_strategy(self, strategy_id: int) -> StrategyResponse:
        """Get strategy by ID"""

        strategy = await self.strategy_repository.get_by_id(strategy_id)
        if not strategy:
            raise StrategyNotFoundError(f"Strategy with id {strategy_id} not found")

        return self._strategy_to_response(strategy)

    async def get_strategies(
        self,
        status: Optional[StrategyStatus] = None,
        symbol: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> List[StrategyResponse]:
        """Get strategies with optional filters"""

        strategies = await self.strategy_repository.get_all(
            status=status, symbol=symbol, limit=limit, offset=offset
        )

        return [self._strategy_to_response(strategy) for strategy in strategies]

    async def update_strategy(
        self, strategy_id: int, request: UpdateStrategyRequest
    ) -> StrategyResponse:
        """
        Update strategy (only allowed in draft/paused state)

        Args:
            strategy_id: Strategy ID
            request: Update request

        Returns:
            Updated strategy response

        Raises:
            StrategyNotFoundError: If strategy not found
            StrategyStateError: If strategy is in wrong state for updates
            StrategyValidationError: If validation fails
        """

        strategy = await self.strategy_repository.get_by_id(strategy_id)
        if not strategy:
            raise StrategyNotFoundError(f"Strategy with id {strategy_id} not found")

        # Check if strategy can be updated
        if strategy.status not in [StrategyStatus.DRAFT, StrategyStatus.PAUSED]:
            raise StrategyStateError(
                message=f"Cannot update strategy in {strategy.status.value} state. "
                "Only draft or paused strategies can be updated.",
                current_state=strategy.status.value
            )

        # Update fields
        if request.name is not None:
            # Check name uniqueness
            existing = await self.strategy_repository.get_by_name(request.name)
            if existing and existing.id != strategy.id:
                raise StrategyValidationError(
                    f"Strategy with name '{request.name}' already exists"
                )
            strategy.update_name(request.name)

        if request.notes is not None:
            strategy.update_notes(request.notes)

        # Update grid parameters if provided
        if any(
            [
                request.peak_price is not None,
                request.capital_usdt is not None,
                request.step_pct is not None,
                request.range_pct is not None,
                request.tp_pct is not None,
            ]
        ):
            new_grid_params = GridParameters(
                peak_price=request.peak_price or strategy.grid_params.peak_price,
                capital_usdt=request.capital_usdt or strategy.grid_params.capital_usdt,
                step_pct=request.step_pct or strategy.grid_params.step_pct,
                range_pct=request.range_pct or strategy.grid_params.range_pct,
                tp_pct=request.tp_pct or strategy.grid_params.tp_pct,
            )

            # Validate new parameters
            validation_errors = self.grid_calculator.validate_grid_parameters(
                new_grid_params
            )
            if validation_errors:
                raise StrategyValidationError(
                    f"Grid validation failed: {', '.join(validation_errors)}"
                )

            strategy.update_grid_params(new_grid_params)

        # Save changes
        updated_strategy = await self.strategy_repository.save(strategy)

        return self._strategy_to_response(updated_strategy)

    async def activate_strategy(self, strategy_id: int) -> StrategyResponse:
        """Activate strategy"""

        strategy = await self.strategy_repository.get_by_id(strategy_id)
        if not strategy:
            raise StrategyNotFoundError(f"Strategy with id {strategy_id} not found")

        # Activate strategy (domain logic handles state validation)
        strategy.activate()

        # Save changes
        updated_strategy = await self.strategy_repository.save(strategy)

        # TODO: Publish domain event
        # event = StrategyActivated(
        #     strategy_id=strategy_id,
        #     symbol=strategy.symbol,
        #     occurred_at=datetime.utcnow()
        # )

        return self._strategy_to_response(updated_strategy)

    async def pause_strategy(self, strategy_id: int) -> StrategyResponse:
        """Pause strategy"""

        strategy = await self.strategy_repository.get_by_id(strategy_id)
        if not strategy:
            raise StrategyNotFoundError(f"Strategy with id {strategy_id} not found")

        strategy.pause()
        updated_strategy = await self.strategy_repository.save(strategy)

        return self._strategy_to_response(updated_strategy)

    async def stop_strategy(self, strategy_id: int) -> StrategyResponse:
        """Stop strategy"""

        strategy = await self.strategy_repository.get_by_id(strategy_id)
        if not strategy:
            raise StrategyNotFoundError(f"Strategy with id {strategy_id} not found")

        strategy.stop()
        updated_strategy = await self.strategy_repository.save(strategy)

        return self._strategy_to_response(updated_strategy)

    async def delete_strategy(self, strategy_id: int) -> bool:
        """Delete strategy (only if not active)"""

        strategy = await self.strategy_repository.get_by_id(strategy_id)
        if not strategy:
            raise StrategyNotFoundError(f"Strategy with id {strategy_id} not found")

        if strategy.status == StrategyStatus.ACTIVE:
            raise StrategyStateError(
                message="Cannot delete active strategy. Stop it first.",
                current_state=strategy.status.value
            )

        return await self.strategy_repository.delete(strategy_id)

    async def calculate_grid(
        self, request: GridCalculationRequest
    ) -> GridCalculationResponse:
        """Calculate grid structure for preview"""

        grid_params = GridParameters(
            peak_price=request.peak_price,
            capital_usdt=request.capital_usdt,
            step_pct=request.step_pct,
            range_pct=request.range_pct,
            tp_pct=request.tp_pct,
        )

        # Validate parameters
        validation_errors = self.grid_calculator.validate_grid_parameters(grid_params)
        if validation_errors:
            raise StrategyValidationError(
                f"Grid validation failed: {', '.join(validation_errors)}"
            )

        # Calculate grid
        result = self.grid_calculator.calculate_grid(grid_params)

        return GridCalculationResponse(
            levels=[
                {
                    "index": level.level_index,
                    "price": float(level.price),
                    "allocated_usdt": float(level.allocated_usdt),
                    "quantity": float(level.quantity),
                    "tp_price": float(level.tp_price),
                }
                for level in result.levels
            ],
            total_levels=result.total_levels,
            total_capital=float(result.total_capital),
            price_range={
                "min_price": float(result.price_range[0]),
                "max_price": float(result.price_range[1]),
            },
            estimated_max_drawdown=float(
                self.grid_calculator.calculate_max_drawdown_estimate(grid_params)
            ),
        )

    def _strategy_to_response(self, strategy: Strategy) -> StrategyResponse:
        """Convert strategy entity to response DTO"""

        return StrategyResponse(
            id=strategy.id,
            name=strategy.name,
            symbol=strategy.symbol,
            peak_price=float(strategy.grid_params.peak_price),
            capital_usdt=float(strategy.grid_params.capital_usdt),
            step_pct=float(strategy.grid_params.step_pct),
            range_pct=float(strategy.grid_params.range_pct),
            tp_pct=float(strategy.grid_params.tp_pct),
            leverage=strategy.grid_params.leverage,
            status=strategy.status.value,
            started_at=strategy.started_at,
            stopped_at=None,  # Strategy entity doesn't have stopped_at
            created_at=strategy.created_at,
            updated_at=strategy.updated_at,
            notes=strategy.notes,
        )
