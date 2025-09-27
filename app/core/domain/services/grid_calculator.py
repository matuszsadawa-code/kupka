"""
Grid calculation domain service
"""
from decimal import ROUND_DOWN, Decimal
from typing import List, NamedTuple

from ..entities.strategy import GridParameters


class GridLevel(NamedTuple):
    """Represents a single grid level"""

    level_index: int
    price: Decimal
    allocated_usdt: Decimal
    quantity: Decimal
    tp_price: Decimal


class GridCalculationResult(NamedTuple):
    """Result of grid calculation"""

    levels: List[GridLevel]
    total_levels: int
    total_capital: Decimal
    price_range: tuple[Decimal, Decimal]  # (min_price, max_price)


class GridCalculatorService:
    """
    Domain service for grid calculations

    Contains pure business logic for calculating grid levels,
    quantities, and take profit prices.
    """

    def __init__(self, price_precision: int = 8, qty_precision: int = 8):
        self.price_precision = price_precision
        self.qty_precision = qty_precision

    def calculate_grid(
        self, grid_params: GridParameters, min_order_size: Decimal = Decimal("0.001")
    ) -> GridCalculationResult:
        """
        Calculate complete grid structure

        Args:
            grid_params: Grid parameters
            min_order_size: Minimum order size from exchange

        Returns:
            GridCalculationResult with all levels

        Raises:
            ValueError: If parameters result in invalid grid
        """
        levels = []

        for i in range(grid_params.levels_count):
            level = self._calculate_level(i, grid_params, min_order_size)
            levels.append(level)

        min_price = levels[-1].price  # Last level has lowest price
        max_price = levels[0].price  # First level has highest price

        return GridCalculationResult(
            levels=levels,
            total_levels=len(levels),
            total_capital=grid_params.capital_usdt,
            price_range=(min_price, max_price),
        )

    def _calculate_level(
        self, index: int, grid_params: GridParameters, min_order_size: Decimal
    ) -> GridLevel:
        """Calculate single grid level"""

        # Calculate level price
        level_pct = Decimal(index) * grid_params.step_pct
        price_multiplier = (Decimal("100") - level_pct) / Decimal("100")
        level_price = self._round_price(grid_params.peak_price * price_multiplier)

        # Calculate allocated capital and quantity
        allocated_usdt = grid_params.capital_per_level
        quantity = self._calculate_quantity(allocated_usdt, level_price, min_order_size)

        # Calculate take profit price
        tp_multiplier = (Decimal("100") + grid_params.tp_pct) / Decimal("100")
        tp_price = self._round_price(level_price * tp_multiplier)

        return GridLevel(
            level_index=index,
            price=level_price,
            allocated_usdt=allocated_usdt,
            quantity=quantity,
            tp_price=tp_price,
        )

    def _calculate_quantity(
        self, allocated_usdt: Decimal, price: Decimal, min_order_size: Decimal
    ) -> Decimal:
        """Calculate order quantity with proper rounding"""

        if price <= 0:
            raise ValueError("Price must be positive")

        # Calculate raw quantity
        raw_qty = allocated_usdt / price

        # Round down to precision
        quantity = self._round_quantity(raw_qty)

        # Ensure minimum order size
        if quantity < min_order_size:
            raise ValueError(
                f"Calculated quantity {quantity} is below minimum {min_order_size}"
            )

        return quantity

    def _round_price(self, price: Decimal) -> Decimal:
        """Round price to exchange precision"""
        return price.quantize(
            Decimal("0.1") ** Decimal(self.price_precision), rounding=ROUND_DOWN
        )

    def _round_quantity(self, quantity: Decimal) -> Decimal:
        """Round quantity to exchange precision"""
        return quantity.quantize(
            Decimal("0.1") ** Decimal(self.qty_precision), rounding=ROUND_DOWN
        )

    def validate_grid_parameters(self, grid_params: GridParameters) -> List[str]:
        """
        Validate grid parameters and return list of errors

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []

        try:
            # Basic validation is done in GridParameters constructor
            # Additional business rules can be added here

            if grid_params.levels_count < 2:
                errors.append("Grid must have at least 2 levels")

            if grid_params.levels_count > 100:
                errors.append("Grid cannot have more than 100 levels")

            if grid_params.capital_per_level < Decimal("1"):
                errors.append("Capital per level must be at least 1 USDT")

        except Exception as e:
            errors.append(str(e))

        return errors

    def calculate_total_exposure(self, grid_params: GridParameters) -> Decimal:
        """Calculate total exposure if all levels are filled"""
        return grid_params.capital_usdt * grid_params.leverage

    def calculate_max_drawdown_estimate(self, grid_params: GridParameters) -> Decimal:
        """
        Estimate maximum drawdown if price drops to bottom of grid

        This is a simplified calculation for risk assessment.
        """
        bottom_price = grid_params.peak_price * (
            (Decimal("100") - grid_params.range_pct) / Decimal("100")
        )

        price_drop_pct = (
            grid_params.peak_price - bottom_price
        ) / grid_params.peak_price

        # Simplified: assume average entry at middle of grid
        avg_entry_pct = grid_params.range_pct / Decimal("2")
        estimated_drawdown = price_drop_pct * avg_entry_pct / Decimal("100")

        return estimated_drawdown * grid_params.capital_usdt
