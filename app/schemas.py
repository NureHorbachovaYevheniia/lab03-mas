from pydantic import BaseModel, Field

class ContextAnalysis(BaseModel):
    context: str = Field(min_length=20)
    requirements: list[str] = Field(min_length=1, max_length=8)
    constraints: list[str] = Field(max_length=8)

class Option(BaseModel):
    name: str
    advantages: list[str] = Field(min_length=1, max_length=5)
    disadvantages: list[str] = Field(min_length=1, max_length=5)

class OptionsAnalysis(BaseModel):
    options: list[Option] = Field(min_length=2, max_length=4)

class ADR(BaseModel):
    context: str = Field(min_length=20)
    options: list[Option] = Field(min_length=2, max_length=4)
    decision: str = Field(min_length=20)
    consequences: list[str] = Field(min_length=2, max_length=8)

class Review(BaseModel):
    approved: bool
    score: int = Field(ge=0, le=10)
    feedback: str
