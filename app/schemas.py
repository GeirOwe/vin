"""
Pydantic schemas for API request/response validation.

This module defines data validation schemas using Pydantic 2.9,
providing type safety, validation, and serialization for API endpoints.
All schemas include field-level validation rules and custom validators
for complex business logic.
"""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import List, Optional, Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class FoodPairing(BaseModel):
    """One dish category from Vinmonopolet, such as Fisk or Grønnsaker."""

    code: str = Field(min_length=1, max_length=8)
    name: str = Field(min_length=1, max_length=80)

    @field_validator("code", "name")
    @classmethod
    def strip_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("food pairing text is empty")
        return cleaned


class GrapeCompositionSchema(BaseModel):
    """
    Schema for grape composition data.
    
    Attributes:
        grape_variety: Name of the grape variety (1-100 characters)
        percentage: Percentage of this variety (0-100, inclusive)
    """
    grape_variety: str = Field(min_length=1, max_length=100)
    percentage: float = Field(ge=0, le=100)


class WineCreateRequest(BaseModel):
    """
    Schema for creating a new wine entry.
    
    Validates wine data including grape composition percentages must sum to 100,
    and drinking window dates must be in correct order.
    
    Attributes:
        name: Wine name (required, 1-255 characters)
        type: Wine type (optional enum)
        producer: Producer name (optional, max 255 characters)
        vintage: Vintage year (optional, 1800-2100)
        country: Country of origin (optional, max 100 characters)
        district: District/region (optional, max 100 characters)
        subdistrict: Subdistrict/subregion (optional, max 100 characters)
        purchase_price: Purchase price (optional, must be >= 0)
        quantity: Initial quantity (optional, must be >= 0)
        drink_after_date: Earliest drinking date (optional)
        drink_before_date: Latest drinking date (optional, must be after drink_after_date)
        grape_composition: List of grape compositions (optional, percentages must sum to ~100)
    
    Validation:
        - Grape composition percentages must sum to approximately 100 (±0.5)
        - Grape varieties must be unique within a composition
        - drink_before_date must be after drink_after_date if both provided
    """
    name: str = Field(min_length=1, max_length=255)
    type: Optional["WineType"] = Field(default=None)
    producer: Optional[str] = Field(default=None, max_length=255)
    vintage: Optional[int] = Field(default=None, ge=1800, le=2100)
    country: Optional[str] = Field(default=None, max_length=100)
    district: Optional[str] = Field(default=None, max_length=100)
    subdistrict: Optional[str] = Field(default=None, max_length=100)
    purchase_price: Optional[float] = Field(default=None, ge=0)
    quantity: Optional[int] = Field(default=None, ge=0)
    drink_after_date: Optional[date] = None
    drink_before_date: Optional[date] = None

    grape_composition: Optional[List[GrapeCompositionSchema]] = None
    label_image_base64: Optional[str] = Field(
        default=None,
        description="Optional label photo as base64 (raw or data-URL)",
    )
    label_image_content_type: Optional[str] = Field(
        default=None,
        max_length=100,
        description="MIME type for label image, e.g. image/jpeg",
    )
    varenummer: Optional[str] = Field(default=None, max_length=32)
    food_pairings: Optional[List[FoodPairing]] = Field(default=None, max_length=12)

    @field_validator("varenummer")
    @classmethod
    def varenummer_digits(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if not cleaned.isdigit():
            raise ValueError("varenummer must contain only digits")
        return cleaned

    @model_validator(mode="after")
    def validate_dates_and_grapes(self) -> "WineCreateRequest":
        if self.drink_after_date and self.drink_before_date:
            if self.drink_after_date >= self.drink_before_date:
                raise ValueError("drink_before_date must be later than drink_after_date")
        if self.grape_composition and len(self.grape_composition) > 0:
            total = sum(gc.percentage for gc in self.grape_composition)
            if abs(total - 100.0) > 0.5:
                raise ValueError("Sum of grape composition percentages must be approximately 100 (±0.5)")
            # Enforce unique grape varieties in the composition
            varieties = [gc.grape_variety.strip().lower() for gc in self.grape_composition]
            if len(set(varieties)) != len(varieties):
                raise ValueError("Duplicate grape varieties are not allowed in grape_composition")
        return self


class WineUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    type: Optional["WineType"] = Field(default=None)
    producer: Optional[str] = Field(default=None, max_length=255)
    vintage: Optional[int] = Field(default=None, ge=1800, le=2100)
    country: Optional[str] = Field(default=None, max_length=100)
    district: Optional[str] = Field(default=None, max_length=100)
    subdistrict: Optional[str] = Field(default=None, max_length=100)
    purchase_price: Optional[float] = Field(default=None, ge=0)
    quantity: Optional[int] = Field(default=None, ge=0)
    drink_after_date: Optional[date] = None
    drink_before_date: Optional[date] = None
    taste_dice: Optional[int] = Field(default=None, ge=1, le=6)
    taste_verdict: Optional[TasteVerdict] = None
    grape_composition: Optional[List[GrapeCompositionSchema]] = None
    label_image_base64: Optional[str] = None
    label_image_content_type: Optional[str] = Field(default=None, max_length=100)
    varenummer: Optional[str] = Field(default=None, max_length=32)
    food_pairings: Optional[List[FoodPairing]] = None

    @field_validator("varenummer")
    @classmethod
    def varenummer_digits(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if not cleaned.isdigit():
            raise ValueError("varenummer must contain only digits")
        return cleaned

    @model_validator(mode="after")
    def validate_dates_and_grapes(self) -> "WineUpdateRequest":
        if self.drink_after_date and self.drink_before_date:
            if self.drink_after_date >= self.drink_before_date:
                raise ValueError("drink_before_date must be later than drink_after_date")
        if self.grape_composition is not None and len(self.grape_composition) > 0:
            total = sum(gc.percentage for gc in self.grape_composition)
            if abs(total - 100.0) > 0.5:
                raise ValueError("Sum of grape composition percentages must be approximately 100 (±0.5)")
            varieties = [gc.grape_variety.strip().lower() for gc in self.grape_composition]
            if len(set(varieties)) != len(varieties):
                raise ValueError("Duplicate grape varieties are not allowed in grape_composition")
        return self


class GrapeCompositionResponse(BaseModel):
    id: int
    grape_variety: str
    percentage: float


class WineResponse(BaseModel):
    id: int
    name: str
    type: Optional["WineType"]
    producer: Optional[str]
    vintage: Optional[int]
    country: Optional[str]
    district: Optional[str]
    subdistrict: Optional[str]
    purchase_price: Optional[float]
    quantity: Optional[int]
    drink_after_date: Optional[date]
    drink_before_date: Optional[date]
    taste_dice: Optional[int] = None
    taste_verdict: Optional[TasteVerdict] = None
    grape_composition: List[GrapeCompositionResponse] = []
    has_label_image: bool = False
    varenummer: Optional[str] = None
    food_pairings: List[FoodPairing] = []
    restocked: bool = False

    class Config:
        from_attributes = True


class DrinkingWindowSuggestionResponse(BaseModel):
    drink_after_date: date
    drink_before_date: date


class LabelGrapeComposition(BaseModel):
    grape_variety: str = Field(min_length=1, max_length=100)
    percentage: Optional[float] = Field(default=None, ge=0, le=100)


class LabelExtractionResponse(BaseModel):
    """Suggested wine fields extracted from a label photo via Grok/xAI."""
    name: Optional[str] = None
    type: Optional["WineType"] = None
    producer: Optional[str] = None
    vintage: Optional[int] = Field(default=None, ge=1800, le=2100)
    country: Optional[str] = None
    district: Optional[str] = None
    subdistrict: Optional[str] = None
    grape_composition: Optional[List[LabelGrapeComposition]] = None
    notes: Optional[str] = None


class BarcodeLookupRequest(BaseModel):
    code: str = Field(min_length=1, max_length=500)


class BarcodeLookupResponse(BaseModel):
    """Suggested wine fields from a Vinmonopolet barcode or QR code. Does not create a wine."""
    name: Optional[str] = None
    type: Optional["WineType"] = None
    producer: Optional[str] = None
    vintage: Optional[int] = Field(default=None, ge=1800, le=2100)
    country: Optional[str] = None
    district: Optional[str] = None
    subdistrict: Optional[str] = None
    grape_composition: Optional[List[LabelGrapeComposition]] = None
    purchase_price: Optional[float] = Field(default=None, ge=0)
    varenummer: Optional[str] = None
    notes: Optional[str] = None
    food_pairings: List[FoodPairing] = []


# Filtering & pagination
class WineType(str, Enum):
    Red = "Red"
    White = "White"
    Rose = "Rose"
    Sparkling = "Sparkling"
    Dessert = "Dessert"
    Fortified = "Fortified"


class TasteVerdict(str, Enum):
    mye_vin_for_pengene = "mye_vin_for_pengene"
    god_men_for_dyr = "god_men_for_dyr"
    styr_unna = "styr_unna"
    fantastisk = "fantastisk"
    grei_nok = "grei_nok"


class WineFilterParameters(BaseModel):
    search_term: Optional[str] = None
    wine_type: Optional[WineType] = None
    vintage: Optional[int] = Field(default=None, ge=1800, le=2100)
    country: Optional[str] = None
    district: Optional[str] = None
    subdistrict: Optional[str] = None
    grape: Optional[str] = None
    food: Optional[str] = Field(default=None, max_length=8)
    drinking_window_status: Optional[Literal["ready_to_drink", "approaching_deadline", "not_ready"]] = None


class WineFilterOptionsResponse(BaseModel):
    types: List[str] = []
    districts: List[str] = []
    grapes: List[str] = []
    foods: List[FoodPairing] = []


class FoodPairingRefreshResponse(BaseModel):
    updated: int
    failed: int
    skipped: int


class PaginationParams(BaseModel):
    page: int = Field(1, ge=1)
    page_size: int = Field(10, ge=1, le=100)


class SortingParams(BaseModel):
    sort_by: Literal[
        "id",
        "name",
        "producer",
        "vintage",
        "type",
        "purchase_price",
        "drink_after_date",
        "drink_before_date",
    ] = "id"
    sort_order: Literal["asc", "desc"] = "desc"


class WineListItem(BaseModel):
    id: int
    name: str
    producer: Optional[str]
    vintage: Optional[int]
    type: Optional["WineType"]
    quantity: Optional[int] = None
    purchase_price: Optional[float] = None
    drink_after_date: Optional[date] = None
    drink_before_date: Optional[date] = None
    taste_dice: Optional[int] = None
    taste_verdict: Optional[TasteVerdict] = None
    grape_composition: List[GrapeCompositionResponse] = []
    has_label_image: bool = False
    varenummer: Optional[str] = None
    food_pairings: List[FoodPairing] = []

    class Config:
        from_attributes = True


class WineListPageResponse(BaseModel):
    items: List[WineListItem]
    page: int
    page_size: int
    total_items: int
    total_pages: int


class WineQuantityUpdateRequest(BaseModel):
    quantity_change: int = Field(description="Change in quantity (positive for increase, negative for decrease)")
    notes: Optional[str] = Field(default=None, max_length=500, description="Optional notes about the inventory change")


class InventoryLogResponse(BaseModel):
    id: int
    wine_id: int
    change_type: str
    quantity_change: int
    new_quantity: int
    notes: Optional[str] = None
    timestamp: datetime

    class Config:
        from_attributes = True


class TastingNoteCreateRequest(BaseModel):
    rating: Optional[int] = Field(default=None, ge=1, le=10, description="Rating from 1 to 10")
    notes: Optional[str] = Field(default=None, max_length=1000, description="Tasting notes")


class TastingNoteResponse(BaseModel):
    id: int
    wine_id: int
    user_id: int
    rating: Optional[int] = None
    notes: Optional[str] = None
    timestamp: datetime

    class Config:
        from_attributes = True


class WineConsumptionResponse(BaseModel):
    wine: WineResponse
    inventory_log: InventoryLogResponse
    tasting_note: Optional[TastingNoteResponse] = None


class CellarMatchRequest(BaseModel):
    """Identify a bottle already in the signed-in user's cellar."""

    varenummer: Optional[str] = Field(default=None, max_length=32)
    name: Optional[str] = Field(default=None, max_length=255)
    producer: Optional[str] = Field(default=None, max_length=255)
    vintage: Optional[int] = Field(default=None, ge=1800, le=2100)

    @field_validator("varenummer")
    @classmethod
    def varenummer_digits(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        digits = "".join(ch for ch in cleaned if ch.isdigit())
        return digits or None


class CellarMatchItem(BaseModel):
    id: int
    name: str
    quantity: int


class CellarMatchResponse(BaseModel):
    matches: List[CellarMatchItem]
