"""The messages whose chart the grammar leaves unfilled, each with its rule."""

# The messages whose chart the grammar leaves unfilled, each with the rule that
# leaves it so. The table records a rule, never what the reader outputs.
CHART_GAPS: dict[int, str] = {
    8763: "its axis reads 3 ticks and one is misread, so the fit has too few inliers",
    8768: "the text names no colour, so the fact reads purple, and the chart holds cyan tags only",
    8774: "the text names no colour, so the fact reads purple, and the chart holds cyan tags only",
    8833: "the image holds several charts, one panel per hedge-short",
    8936: (
        "the text states the take and the stop, and the fill drawn on the chart "
        "that settles the close's execution kind has no grammar rule"
    ),
}
