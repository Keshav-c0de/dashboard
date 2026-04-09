from pydantic import BaseModel, Field

class Company(BaseModel):
    name: str = Field(..., description="Name of the company")
    website: str = Field(..., example="https://www.example.com")