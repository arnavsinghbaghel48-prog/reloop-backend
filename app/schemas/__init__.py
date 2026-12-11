from pydantic import BaseModel
from datetime import datetime
from pydantic import ConfigDict
from typing import Literal
from pydantic import Field, model_validator


class RepairRequestCreate(BaseModel):
    item_name: str
    category: str
    description: str
    location: str

class RepairRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    item_name: str
    category: str
    description: str
    location: str
    status: str
    selected_provider_id: int | None
    created_at: datetime

class SignupRequest(BaseModel):
    name: str = Field(min_length=2, max_length=50)
    email: str
    password: str = Field(min_length=8)

    role: Literal["customer", "provider"] = "customer"

    experience_years: int | None = None
    description: str | None = None
    service_location: str | None = None

    @model_validator(mode="after")
    def validate_provider_details(self):

        if self.role == "provider":

            if self.experience_years is None or self.experience_years < 0:
                raise ValueError("Valid experience is required.")

            if not self.description or not self.description.strip():
                raise ValueError("Provider description is required.")

            if not self.service_location or not self.service_location.strip():
                raise ValueError("Service location is required.")

        return self

class SignupResponse(BaseModel):
    id: int
    name: str
    email: str
    role: str
    message: str

class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str
    message: str

class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    role: str

class ApplicationCreate(BaseModel):
    proposed_price: float = Field(gt=0)
    estimated_days: int = Field(gt=0)
    message: str = Field(min_length=10, max_length=1000)


class ApplicationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    repair_request_id: int
    provider_id: int
    proposed_price: float
    estimated_days: int
    message: str
    status: str
    created_at: datetime

class SelectProviderRequest(BaseModel):
    application_id: int = Field(gt=0)

class ReviewCreate(BaseModel):
    repair_request_id: int = Field(gt=0)
    rating: int = Field(ge=1, le=5)
    comment: str = Field(min_length=5, max_length=1000)


class ReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    repair_request_id: int
    provider_id: int
    rating: int
    comment: str
    created_at: datetime