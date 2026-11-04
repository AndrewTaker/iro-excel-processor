import io

from pydantic import BaseModel


class UploadFileForm(BaseModel):
    file: io.BytesIO
