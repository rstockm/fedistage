# Design

The pages follow the deletion of talks (ADR 0015): only `is_staff`, 404 for everyone else, a confirmation for every step that cannot be undone. `events.merge` and `events.delete` keep `Talk.event` and the search in step, like `events.update`. On merging, the chosen event keeps its name and values; the other one only fills its gaps.
