"""Errors for the person using the calculator."""

from decimal import Decimal


class UserError(ValueError):
    """An explanation that can be translated.

    The page looks up `template` in its translations and puts `values` into it. `field` names
    the input to correct, when there is one.
    """

    def __init__(self, template: str, field: str | None = None, **values: object) -> None:
        self.template = template
        self.field = field
        self.values = values
        texts = {
            name: f"{value:,.2f}" if isinstance(value, Decimal) else value
            for name, value in values.items()
        }
        super().__init__(template.format(**texts))
