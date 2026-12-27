from typing import Literal

from pydantic import BaseModel, EmailStr, Field

Diet = Literal["veg", "jain", "eggetarian", "nonveg"]


class Profile(BaseModel):
    address: str = Field(default="", max_length=300)
    city: str = Field(default="Bengaluru", max_length=60)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    diet: Diet = "nonveg"
    allergens: list[str] = Field(default_factory=list, max_length=30)
    budget: int = Field(default=500, ge=1, le=100000)


class UserRegister(Profile):
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
