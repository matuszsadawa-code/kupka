"""
Mapper between Strategy domain entity and SQLAlchemy model
"""

from ....core.domain.entities.strategy import GridParameters, Strategy, StrategyStatus
from ..models.strategy import Strategy as StrategyModel


class StrategyMapper:
    """Maps between Strategy entity and StrategyModel"""

    def entity_to_model(self, entity: Strategy) -> StrategyModel:
        """Convert Strategy entity to SQLAlchemy model"""

        model = StrategyModel(
            name=entity.name,
            symbol=entity.symbol,
            peak_price=entity.grid_params.peak_price,
            capital_usdt=entity.grid_params.capital_usdt,
            step_pct=entity.grid_params.step_pct,
            range_pct=entity.grid_params.range_pct,
            tp_pct=entity.grid_params.tp_pct,
            leverage=entity.grid_params.leverage,
            status=entity.status.value,
            notes=entity.notes,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
            started_at=entity.started_at,
        )

        if entity.id:
            model.id = entity.id  # type: ignore

        return model

    def model_to_entity(self, model: StrategyModel) -> Strategy:
        """Convert SQLAlchemy model to Strategy entity"""

        grid_params = GridParameters(
            peak_price=model.peak_price,  # type: ignore
            capital_usdt=model.capital_usdt,  # type: ignore
            step_pct=model.step_pct,  # type: ignore
            range_pct=model.range_pct,  # type: ignore
            tp_pct=model.tp_pct,  # type: ignore
            leverage=model.leverage,  # type: ignore
        )

        entity = Strategy(
            name=model.name,  # type: ignore
            symbol=model.symbol,  # type: ignore
            grid_params=grid_params,
            status=StrategyStatus(model.status),
            notes=model.notes,  # type: ignore
            created_at=model.created_at,  # type: ignore
            updated_at=model.updated_at,  # type: ignore
            started_at=model.started_at,  # type: ignore
        )

        # Set the ID directly
        entity._id = model.id if model.id else None  # type: ignore

        return entity

    def update_model_from_entity(self, model: StrategyModel, entity: Strategy) -> None:
        """Update SQLAlchemy model from Strategy entity"""

        model.name = entity.name  # type: ignore
        model.symbol = entity.symbol  # type: ignore
        model.peak_price = entity.grid_params.peak_price  # type: ignore
        model.capital_usdt = entity.grid_params.capital_usdt  # type: ignore
        model.step_pct = entity.grid_params.step_pct  # type: ignore
        model.range_pct = entity.grid_params.range_pct  # type: ignore
        model.tp_pct = entity.grid_params.tp_pct  # type: ignore
        model.leverage = entity.grid_params.leverage  # type: ignore
        model.status = entity.status.value  # type: ignore
        model.notes = entity.notes  # type: ignore
        model.updated_at = entity.updated_at  # type: ignore
        model.started_at = entity.started_at  # type: ignore
