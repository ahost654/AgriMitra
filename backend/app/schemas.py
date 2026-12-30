"""Shared Pydantic schemas for AgriMitra AI API endpoints."""

from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class ChatMessageRequest(BaseModel):
    conversation_id: Optional[str] = None
    message: str = Field(..., min_length=1, max_length=6000)
    language: str = "te"
    farm_id: Optional[str] = None
    image_ids: list[str] = Field(default_factory=list, max_length=4)
    mode: Literal["chat", "voice", "camera"] = "chat"
    provider: Optional[str] = None
    model: Optional[str] = None
    max_tokens: int = Field(default=900, ge=64, le=4096)


class MemoryUpsertRequest(BaseModel):
    category: str = "general"
    memory_key: str = Field(..., min_length=1, max_length=120)
    memory_value: str = Field(..., min_length=1, max_length=2000)


class FarmCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    location: str = ""
    state: str = "Telangana"
    district: str = ""
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    area_value: float = Field(default=1.0, gt=0)
    area_unit: str = "acre"
    soil_type: str = ""
    soil_ph: Optional[float] = Field(default=None, ge=0, le=14)
    nitrogen: Optional[float] = Field(default=None, ge=0)
    phosphorus: Optional[float] = Field(default=None, ge=0)
    potassium: Optional[float] = Field(default=None, ge=0)
    water_source: str = ""
    irrigation_method: str = ""
    water_availability: str = "medium"
    budget_inr: Optional[float] = Field(default=None, ge=0)
    labour_availability: str = "medium"
    equipment_notes: str = ""
    notes: str = ""


class FieldCreateRequest(BaseModel):
    farm_id: str
    name: str = Field(..., min_length=1, max_length=120)
    area_value: float = Field(default=1.0, gt=0)
    area_unit: str = "acre"
    soil_type: str = ""
    soil_ph: Optional[float] = Field(default=None, ge=0, le=14)
    current_crop: str = ""
    previous_crop: str = ""
    notes: str = ""


class CropCycleCreateRequest(BaseModel):
    farm_id: str
    field_id: Optional[str] = None
    crop_name: str = Field(..., min_length=1, max_length=100)
    season: str = "Kharif"
    sowing_date: str = ""
    expected_harvest_date: str = ""
    notes: str = ""


class FarmActivityCreateRequest(BaseModel):
    farm_id: Optional[str] = None
    field_id: Optional[str] = None
    activity_type: str = "general"
    title: str = Field(..., min_length=1, max_length=160)
    notes: str = ""
    activity_date: str
    cost_inr: float = Field(default=0, ge=0)


class ReminderCreateRequest(BaseModel):
    farm_id: Optional[str] = None
    title: str = Field(..., min_length=1, max_length=160)
    category: str = "general"
    due_date: str
    due_time: str = "08:00"
    notes: str = ""


class CropRecommendRequest(BaseModel):
    farm_id: Optional[str] = None
    state: str = "Telangana"
    season: Literal["Kharif", "Rabi", "Zaid"] = "Kharif"
    soil_type: str = "loamy"
    soil_ph: Optional[float] = Field(default=6.8, ge=3.0, le=10.0)
    area_acres: float = Field(default=2.0, gt=0)
    water_availability: Literal["low", "medium", "high"] = "medium"
    irrigation_method: str = "drip"
    expected_rainfall_mm: Optional[float] = Field(default=None, ge=0)
    budget_inr: Optional[float] = Field(default=None, ge=0)
    labour_availability: Literal["low", "medium", "high"] = "medium"
    previous_crop: str = ""
    max_duration_days: Optional[int] = Field(default=None, ge=30, le=400)
    risk_tolerance: Literal["low", "medium", "high"] = "medium"
    explain_with_ai: bool = False
    language: str = "en"


class IrrigationPlanRequest(BaseModel):
    farm_id: Optional[str] = None
    crop_name: str
    growth_stage: Literal["initial", "development", "mid", "late"] = "mid"
    area_acres: float = Field(default=1.0, gt=0)
    soil_type: str = "loamy"
    irrigation_method: str = "drip"
    et0_mm_per_day: float = Field(default=5.0, ge=0.1, le=20.0)
    expected_rainfall_mm_week: float = Field(default=0.0, ge=0)
    water_available_liters_week: Optional[float] = Field(default=None, ge=0)


class FinancialPlanRequest(BaseModel):
    farm_id: Optional[str] = None
    title: str = "Crop Budget Plan"
    crop_name: str = "Crop"
    area_acres: float = Field(default=1.0, gt=0)
    seed_cost: float = Field(default=0, ge=0)
    fertilizer_cost: float = Field(default=0, ge=0)
    pesticide_ipm_cost: float = Field(default=0, ge=0)
    labour_cost: float = Field(default=0, ge=0)
    irrigation_cost: float = Field(default=0, ge=0)
    equipment_cost: float = Field(default=0, ge=0)
    transport_cost: float = Field(default=0, ge=0)
    other_cost: float = Field(default=0, ge=0)
    expected_yield_quintals_per_acre: float = Field(default=0, ge=0)
    expected_price_per_quintal: float = Field(default=0, ge=0)
    available_budget_inr: Optional[float] = Field(default=None, ge=0)
    save: bool = False


class AgriChatImportPayload(BaseModel):
    """Structured JSON exported by notebooks/AgriMitra_Colab.ipynb."""
    schema_version: str = "1.0"
    source: str = "agrichat-colab"
    model: str = "boudiafA/AgriChat"
    base_model: str = "llava-hf/llava-onevision-qwen2-7b-ov-hf"
    crop_name: Optional[str] = ""
    identified_crop: Optional[str] = ""
    question: Optional[str] = ""
    raw_output: Optional[str] = ""
    symptoms: list[str] = Field(default_factory=list)
    possible_conditions: list[dict[str, Any] | str] = Field(default_factory=list)
    alternative_explanations: list[str] = Field(default_factory=list)
    qualitative_confidence: str = "medium"
    visible_severity: str = "uncertain"
    supporting_evidence: str = ""
    missing_information: list[str] = Field(default_factory=list)
    immediate_actions: list[str] = Field(default_factory=list)
    preventive_measures: list[str] = Field(default_factory=list)
    followup_instructions: str = ""
    expert_confirmation_needed: bool = True
    references: list[dict[str, Any] | str] = Field(default_factory=list)
    farm_id: Optional[str] = None
    image_ids: list[str] = Field(default_factory=list)
    language: str = "en"


class SoilReportUpdateRequest(BaseModel):
    lab_name: Optional[str] = None
    sample_date: Optional[str] = None
    ph: Optional[float] = Field(default=None, ge=0, le=14)
    nitrogen: Optional[float] = Field(default=None, ge=0)
    phosphorus: Optional[float] = Field(default=None, ge=0)
    potassium: Optional[float] = Field(default=None, ge=0)
    organic_carbon: Optional[float] = Field(default=None, ge=0)
    electrical_conductivity: Optional[float] = Field(default=None, ge=0)
    micronutrients: Optional[dict[str, Any]] = None
    confirmed_by_user: bool = True


class SettingsUpdateRequest(BaseModel):
    updates: dict[str, Any]


class KnowledgeIngestRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    publisher: str = "User Curated"
    source_url: str = ""
    published_date: str = ""
    crop: str = "general"
    region: str = "India"
    category: str = "advisory"
    content: str = Field(..., min_length=10)


class ProfileUpdateRequest(BaseModel):
    name: Optional[str] = None
    language: Optional[str] = None
    region: Optional[str] = None
    state: Optional[str] = None
    district: Optional[str] = None
    new_password: Optional[str] = None
    current_password: Optional[str] = None
