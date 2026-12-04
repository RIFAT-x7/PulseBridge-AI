from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid",str_strip_whitespace=True)


class Login(Body):
    username: str = Field(min_length=1,max_length=80)
    password: str = Field(min_length=1,max_length=256)


class Consent(Body):
    accepted: Literal[True]


class Device(Body):
    name: str = Field(min_length=1,max_length=80)
    source: Literal["hardware","virtual","wokwi"] = "hardware"


class Examination(Body):
    device_id: UUID
    mode: Literal["heart","lung"]
    site: str
    duration: Literal[20,30,60]

    @model_validator(mode="after")
    def check_site(self):
        sites = {"heart":{"AV","PV","TV","MV"},"lung":{"posterior-left","posterior-right"}}
        if self.site not in sites[self.mode]:
            raise ValueError("Unsupported placement for this mode")
        return self


class Simulation(Body):
    offline: bool = False


class Review(Body):
    text: str = Field(min_length=1,max_length=3000)
    repeat: bool = False


class Cycle(Body):
    start_s: float = Field(ge=0,lt=60,allow_inf_nan=False)
    end_s: float = Field(gt=0,le=60,allow_inf_nan=False)

    @model_validator(mode="after")
    def check_bounds(self):
        if round(self.end_s * 16000) - round(self.start_s * 16000) < 4000:
            raise ValueError("Select a complete cycle of at least 0.25 seconds")
        return self
