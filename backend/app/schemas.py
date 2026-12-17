from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_validator
from typing import Optional

class RegisterIn(BaseModel):
    name: str = Field(min_length=2,max_length=120)
    email: EmailStr
    password: str = Field(min_length=10,max_length=128)
    @field_validator('password')
    @classmethod
    def password_byte_limit(cls,v):
        if len(v.encode('utf-8')) > 72: raise ValueError('Password must be at most 72 UTF-8 bytes')
        return v
    @field_validator('name')
    @classmethod
    def clean_name(cls,v):
        v=v.strip()
        if len(v)<2: raise ValueError('Name must contain at least two characters')
        return v
class LoginIn(BaseModel): email: EmailStr; password: str
class Profile(BaseModel):
    age: Optional[int]=Field(default=None,ge=0,le=120)
    state: Optional[str]=None
    annual_income: Optional[float]=Field(default=None,ge=0)
    gender: Optional[str]=None
    occupation: Optional[str]=None
    category: Optional[str]=None
    rural_urban: Optional[str]=None
    disability: Optional[bool]=None
class SearchIn(BaseModel):
    query: str = Field(default='',max_length=300)
    profile: Profile = Field(default_factory=Profile)
    category: Optional[str]=None
    state: Optional[str]=None
    limit: int=Field(default=30,ge=1,le=100)
class SchemeIn(BaseModel):
    name:str=Field(min_length=3,max_length=300)
    ministry:str='Government department'
    category:str=Field(min_length=2,max_length=100)
    jurisdiction:str='Central'
    summary:str=Field(min_length=5)
    benefits:str=''
    eligibility:list[str]=Field(default_factory=list)
    documents:list[str]=Field(default_factory=list)
    application_steps:list[str]=Field(default_factory=list)
    official_url:str=Field(min_length=10,max_length=1000)
    states:list[str]=Field(default_factory=list)
