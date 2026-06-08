from enum import Enum as PyEnum

from sqlalchemy import Enum


def enum_type(enum_cls: type[PyEnum], name: str) -> Enum:
    return Enum(enum_cls, name=name, values_callable=lambda values: [item.value for item in values])
