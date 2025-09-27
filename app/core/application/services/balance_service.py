"""
Balance Service for tracking USDT futures balance changes
"""
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Optional

import structlog
from sqlalchemy import and_, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ....infrastructure.external.bingx.client import BingXBalance, get_bingx_client
from ....infrastructure.persistence.models.balance import (
    BalanceHistory,
    BalanceSummary,
)

logger = structlog.get_logger(__name__)


class BalanceService:
    """
    Service for managing USDT futures balance tracking and calculations
    
    Handles:
    - Recording balance snapshots from BingX API
    - Calculating balance changes over time periods
    - Excluding deposits/withdrawals from P&L calculations
    """

    def __init__(self, db_session: AsyncSession):
        self.db = db_session

    async def record_balance_snapshot(self) -> Optional[BalanceHistory]:
        """
        Record current USDT balance from BingX API
        
        Returns:
            BalanceHistory record if successful, None otherwise
        """
        try:
            # Get current balance from BingX
            client = await get_bingx_client()
            balance = await client.get_usdt_balance()
            
            if not balance:
                logger.warning("No USDT balance received from BingX")
                return None

            # Get previous balance for change calculation
            previous_balance = await self._get_latest_balance()
            
            # Calculate changes
            balance_change = None
            balance_change_pct = None
            
            if previous_balance:
                current_total = Decimal(balance.total)
                previous_total = previous_balance.total_balance
                
                balance_change = current_total - previous_total
                
                if previous_total > 0:
                    balance_change_pct = (balance_change / previous_total) * 100

            # Create new balance record
            balance_record = BalanceHistory(
                timestamp=datetime.utcnow(),
                total_balance=Decimal(balance.total),
                available_balance=Decimal(balance.available),
                position_margin=Decimal(balance.position_margin),
                order_margin=Decimal(balance.order_margin),
                balance_change=balance_change,
                balance_change_pct=balance_change_pct,
                source="bingx_futures",
            )

            self.db.add(balance_record)
            await self.db.commit()
            await self.db.refresh(balance_record)

            logger.info(
                "Recorded balance snapshot",
                total_balance=float(balance_record.total_balance),
                balance_change=float(balance_change) if balance_change else None,
                balance_change_pct=float(balance_change_pct) 
                if balance_change_pct else None,
            )

            return balance_record

        except Exception as e:
            logger.error("Failed to record balance snapshot", error=str(e))
            await self.db.rollback()
            return None

    async def get_balance_changes(
        self, days: int = 30
    ) -> Dict[str, Optional[Decimal]]:
        """
        Get balance changes for different time periods
        
        Args:
            days: Maximum number of days to look back
            
        Returns:
            Dict with current, 7d, and 30d balance data
        """
        try:
            now = datetime.utcnow()
            
            # Get current balance
            current_balance = await self._get_latest_balance()
            current_total = (
                current_balance.total_balance if current_balance else Decimal("0")
            )

            # Get balance 7 days ago
            seven_days_ago = now - timedelta(days=7)
            balance_7d = await self._get_balance_at_time(seven_days_ago)
            
            # Get balance 30 days ago
            thirty_days_ago = now - timedelta(days=30)
            balance_30d = await self._get_balance_at_time(thirty_days_ago)

            # Calculate changes (excluding deposits/withdrawals)
            change_7d = None
            change_30d = None

            if balance_7d:
                change_7d = current_total - balance_7d.total_balance

            if balance_30d:
                change_30d = current_total - balance_30d.total_balance

            return {
                "current": current_total,
                "7d": change_7d,
                "30d": change_30d,
            }

        except Exception as e:
            logger.error("Failed to get balance changes", error=str(e))
            return {
                "current": Decimal("0"),
                "7d": None,
                "30d": None,
            }

    async def get_balance_history(
        self, 
        days: int = 30, 
        limit: int = 100
    ) -> List[BalanceHistory]:
        """
        Get balance history for the specified period
        
        Args:
            days: Number of days to look back
            limit: Maximum number of records to return
            
        Returns:
            List of BalanceHistory records
        """
        try:
            start_date = datetime.utcnow() - timedelta(days=days)
            
            query = (
                select(BalanceHistory)
                .where(BalanceHistory.timestamp >= start_date)
                .order_by(desc(BalanceHistory.timestamp))
                .limit(limit)
            )
            
            result = await self.db.execute(query)
            return list(result.scalars().all())

        except Exception as e:
            logger.error("Failed to get balance history", error=str(e))
            return []

    async def calculate_balance_summary(
        self, period_type: str = "30d"
    ) -> Optional[BalanceSummary]:
        """
        Calculate and store balance summary for a period
        
        Args:
            period_type: Type of period (1d, 7d, 30d)
            
        Returns:
            BalanceSummary record if successful
        """
        try:
            # Parse period type
            days_map = {"1d": 1, "7d": 7, "30d": 30}
            days = days_map.get(period_type, 30)
            
            now = datetime.utcnow()
            period_start = now - timedelta(days=days)
            
            # Get balance data for the period
            query = (
                select(BalanceHistory)
                .where(
                    and_(
                        BalanceHistory.timestamp >= period_start,
                        BalanceHistory.timestamp <= now,
                    )
                )
                .order_by(BalanceHistory.timestamp)
            )
            
            result = await self.db.execute(query)
            balances = list(result.scalars().all())
            
            if not balances:
                logger.warning(f"No balance data found for period {period_type}")
                return None

            # Calculate summary metrics
            start_balance = balances[0].total_balance
            end_balance = balances[-1].total_balance
            balance_change = end_balance - start_balance
            balance_change_pct = (
                (balance_change / start_balance) * 100 
                if start_balance > 0 else Decimal("0")
            )

            # Calculate min, max, avg
            balance_values = [b.total_balance for b in balances]
            min_balance = min(balance_values)
            max_balance = max(balance_values)
            avg_balance = sum(balance_values) / len(balance_values)

            # Calculate volatility (standard deviation)
            if len(balance_values) > 1:
                mean = avg_balance
                variance = sum(
                    (x - mean) ** 2 for x in balance_values
                ) / len(balance_values)
                volatility = (variance ** Decimal("0.5")) / mean * 100
            else:
                volatility = Decimal("0")

            # Calculate max drawdown
            max_drawdown_pct = self._calculate_max_drawdown(balance_values)

            # Create or update summary
            summary = BalanceSummary(
                period_type=period_type,
                period_start=period_start,
                period_end=now,
                start_balance=start_balance,
                end_balance=end_balance,
                balance_change=balance_change,
                balance_change_pct=balance_change_pct,
                min_balance=min_balance,
                max_balance=max_balance,
                avg_balance=avg_balance,
                balance_volatility=volatility,
                max_drawdown_pct=max_drawdown_pct,
                source="bingx_futures",
            )

            self.db.add(summary)
            await self.db.commit()
            await self.db.refresh(summary)

            logger.info(
                "Calculated balance summary",
                period_type=period_type,
                balance_change=float(balance_change),
                balance_change_pct=float(balance_change_pct),
            )

            return summary

        except Exception as e:
            logger.error(
                "Failed to calculate balance summary", 
                period_type=period_type, 
                error=str(e)
            )
            await self.db.rollback()
            return None

    async def _get_latest_balance(self) -> Optional[BalanceHistory]:
        """Get the most recent balance record"""
        query = (
            select(BalanceHistory)
            .order_by(desc(BalanceHistory.timestamp))
            .limit(1)
        )
        
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def _get_balance_at_time(
        self, target_time: datetime
    ) -> Optional[BalanceHistory]:
        """
        Get balance record closest to the target time
        
        Args:
            target_time: Target datetime to find balance for
            
        Returns:
            BalanceHistory record closest to target time
        """
        query = (
            select(BalanceHistory)
            .where(BalanceHistory.timestamp <= target_time)
            .order_by(desc(BalanceHistory.timestamp))
            .limit(1)
        )
        
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    def _calculate_max_drawdown(
        self, balance_values: List[Decimal]
    ) -> Decimal:
        """
        Calculate maximum drawdown percentage
        
        Args:
            balance_values: List of balance values in chronological order
            
        Returns:
            Maximum drawdown as percentage
        """
        if len(balance_values) < 2:
            return Decimal("0")

        max_drawdown = Decimal("0")
        peak = balance_values[0]

        for balance in balance_values[1:]:
            if balance > peak:
                peak = balance
            else:
                drawdown = (peak - balance) / peak * 100
                if drawdown > max_drawdown:
                    max_drawdown = drawdown

        return max_drawdown

    async def cleanup_old_records(self, days_to_keep: int = 90) -> int:
        """
        Clean up old balance history records
        
        Args:
            days_to_keep: Number of days of history to keep
            
        Returns:
            Number of records deleted
        """
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)
            
            # Delete old balance history records
            delete_query = select(BalanceHistory).where(
                BalanceHistory.timestamp < cutoff_date
            )
            
            result = await self.db.execute(delete_query)
            old_records = result.scalars().all()
            
            for record in old_records:
                await self.db.delete(record)
            
            await self.db.commit()
            
            deleted_count = len(old_records)
            logger.info(
                "Cleaned up old balance records", 
                deleted_count=deleted_count,
                cutoff_date=cutoff_date.isoformat()
            )
            
            return deleted_count

        except Exception as e:
            logger.error("Failed to cleanup old balance records", error=str(e))
            await self.db.rollback()
            return 0
