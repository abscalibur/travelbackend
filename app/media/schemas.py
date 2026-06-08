from pydantic import BaseModel, Field, model_validator

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}


class UploadUrlRequest(BaseModel):
    file_name: str = Field(min_length=1, max_length=255)
    content_type: str = Field(min_length=1, max_length=100)
    purpose: str = Field(min_length=1, max_length=80)

    @model_validator(mode="after")
    def validate_media(self) -> "UploadUrlRequest":
        if self.content_type not in ALLOWED_IMAGE_TYPES:
            raise ValueError("content_type must be image/jpeg, image/png, or image/webp")
        if self.purpose != "event_poster":
            raise ValueError("purpose must be event_poster")
        return self


class UploadUrlResponse(BaseModel):
    upload_url: str
    file_url: str
    storage_key: str
