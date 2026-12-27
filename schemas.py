from pydantic import BaseModel,EmailStr, Field

class user_reg(BaseModel):
    username: str = Field(min_length=3, max_length=50)

    email: EmailStr

    password: str = Field(min_length=8)

class user_login(BaseModel):
    email: EmailStr
    password:str

class user_resp(BaseModel):
    id:int
    username: str
    email:EmailStr
    

    model_config={"from_attributes":True}