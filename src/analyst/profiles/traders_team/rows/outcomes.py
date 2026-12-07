from ..table import Row

OUTCOME_ROWS: tuple[Row, ...] = (
    Row("среднесрочных", role="outcome", reference="none", reason="companion label"),
    Row("средняя ТВХ", role="outcome", reference="none", reason="commentary"),
    Row(
        "можно было и подождать",
        role="outcome",
        reference="none",
        reason="commentary",
    ),
)
