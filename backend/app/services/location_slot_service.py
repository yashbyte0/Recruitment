"""
Location Slot Service
Manages location slot availability and historical demand analysis
"""
from datetime import date, datetime, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_

from app.models.location_slot import LocationSlot
from app.models.posting import Posting
from app.models.enums import FieldTypeEnum


class LocationSlotService:
    """Service for managing location slot availability and demand analysis"""

    def get_available_slots(
        self,
        db: Session,
        location_name: str,
        field_type: FieldTypeEnum
    ) -> List[LocationSlot]:
        """
        Get current available slots for a location and field type.

        Returns active slots that are currently valid.
        """
        today = date.today()

        return db.query(LocationSlot).filter(
            LocationSlot.location_name == location_name,
            LocationSlot.field_type == field_type,
            LocationSlot.is_active == True,
            LocationSlot.valid_from <= today,
            or_(
                LocationSlot.valid_until >= today,
                LocationSlot.valid_until.is_(None)
            )
        ).all()

    def get_all_available_slots(
        self,
        db: Session,
        is_active: bool = True
    ) -> List[LocationSlot]:
        """Get all available slots across all locations."""
        today = date.today()

        query = db.query(LocationSlot)

        if is_active:
            query = query.filter(
                LocationSlot.is_active == True,
                LocationSlot.valid_from <= today,
                or_(
                    LocationSlot.valid_until >= today,
                    LocationSlot.valid_until.is_(None)
                )
            )

        return query.order_by(
            LocationSlot.priority,
            LocationSlot.location_name
        ).all()

    def get_historical_demand(
        self,
        db: Session,
        location_name: str,
        years: int = 2
    ) -> Dict[str, Any]:
        """
        Analyze historical posting patterns for a location.

        Returns:
            - average posting duration (in months)
            - total posting count
            - rank distribution
            - field type distribution
            - demand trend (increasing/stable/decreasing)
        """
        cutoff_date = datetime.now() - timedelta(days=365 * years)

        # Query all postings to this location within the time range
        postings = db.query(Posting).filter(
            Posting.location_name == location_name,
            Posting.start_date >= cutoff_date
        ).all()

        if not postings:
            return {
                "location_name": location_name,
                "years_analyzed": years,
                "total_postings": 0,
                "avg_duration_months": 0,
                "rank_distribution": {},
                "field_type_distribution": {},
                "demand_trend": "unknown"
            }

        # Calculate average duration (for completed postings)
        completed_postings = [p for p in postings if p.end_date]
        if completed_postings:
            total_days = sum(
                (p.end_date - p.start_date).days
                for p in completed_postings
            )
            avg_duration_months = round((total_days / len(completed_postings)) / 30.44, 1)
        else:
            avg_duration_months = 0

        # Rank distribution
        rank_distribution = {}
        for posting in postings:
            # Get candidate rank for this posting
            candidate = posting.candidate
            if candidate:
                rank = candidate.rank.value
                rank_distribution[rank] = rank_distribution.get(rank, 0) + 1

        # Field type distribution
        field_type_distribution = {}
        for posting in postings:
            field_type = posting.field_type.value
            field_type_distribution[field_type] = field_type_distribution.get(field_type, 0) + 1

        # Simple demand trend based on posting frequency
        # Compare recent 6 months to previous period
        recent_cutoff = datetime.now() - timedelta(days=180)
        older_cutoff = datetime.now() - timedelta(days=360)

        recent_count = sum(
            1 for p in postings
            if p.start_date >= recent_cutoff
        )
        older_count = sum(
            1 for p in postings
            if older_cutoff <= p.start_date < recent_cutoff
        )

        if older_count == 0:
            demand_trend = "stable"
        elif recent_count > older_count * 1.2:
            demand_trend = "increasing"
        elif recent_count < older_count * 0.8:
            demand_trend = "decreasing"
        else:
            demand_trend = "stable"

        return {
            "location_name": location_name,
            "years_analyzed": years,
            "total_postings": len(postings),
            "completed_postings": len(completed_postings),
            "avg_duration_months": avg_duration_months,
            "rank_distribution": rank_distribution,
            "field_type_distribution": field_type_distribution,
            "demand_trend": demand_trend,
            "recent_postings": recent_count,
            "older_postings": older_count
        }

    def predict_future_demand(
        self,
        db: Session,
        location_name: str,
        field_type: FieldTypeEnum
    ) -> Dict[str, Any]:
        """
        Predict future demand based on historical patterns.

        Returns predicted demand for the next 3, 6, and 12 months.
        """
        # Get historical data
        historical = self.get_historical_demand(db, location_name, years=3)

        # Base prediction on recent trend and average monthly postings
        avg_monthly_postings = historical["total_postings"] / (historical["years_analyzed"] * 12)

        # Adjust based on trend
        trend_multiplier = {
            "increasing": 1.2,
            "stable": 1.0,
            "decreasing": 0.8,
            "unknown": 1.0
        }.get(historical["demand_trend"], 1.0)

        return {
            "location_name": location_name,
            "field_type": field_type.value,
            "historical_avg_monthly": round(avg_monthly_postings, 1),
            "demand_trend": historical["demand_trend"],
            "predictions": {
                "3_months": round(avg_monthly_postings * 3 * trend_multiplier, 1),
                "6_months": round(avg_monthly_postings * 6 * trend_multiplier, 1),
                "12_months": round(avg_monthly_postings * 12 * trend_multiplier, 1)
            },
            "confidence": "medium"  # Based on 3 years of data
        }

    def get_slot_summary(
        self,
        db: Session,
        location_name: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get summary of available slots grouped by location.
        """
        today = date.today()

        query = db.query(
            LocationSlot.location_name,
            LocationSlot.field_type,
            func.sum(LocationSlot.slots_available).label('total_slots')
        ).filter(
            LocationSlot.is_active == True,
            LocationSlot.valid_from <= today,
            or_(
                LocationSlot.valid_until >= today,
                LocationSlot.valid_until.is_(None)
            )
        )

        if location_name:
            query = query.filter(LocationSlot.location_name == location_name)

        results = query.group_by(
            LocationSlot.location_name,
            LocationSlot.field_type
        ).order_by(
            LocationSlot.location_name,
            LocationSlot.field_type
        ).all()

        return [
            {
                "location_name": r.location_name,
                "field_type": r.field_type.value if hasattr(r.field_type, 'value') else str(r.field_type),
                "available_slots": int(r.total_slots or 0)
            }
            for r in results
        ]

    def check_candidate_eligibility_for_slot(
        self,
        db: Session,
        candidate_rank: str,
        slot: LocationSlot
    ) -> bool:
        """
        Check if a candidate's rank matches the slot requirements.

        Returns True if candidate is eligible for the slot.
        """
        if not slot.rank_required:
            return True

        # Check if candidate's rank is in the required ranks list
        return candidate_rank in slot.rank_required


# Singleton instance
_location_slot_service = None


def get_location_slot_service() -> LocationSlotService:
    """Get or create the location slot service singleton"""
    global _location_slot_service
    if _location_slot_service is None:
        _location_slot_service = LocationSlotService()
    return _location_slot_service
