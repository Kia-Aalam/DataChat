import re

DATE_RE = re.compile(r"\d{4}-\d{2}(-\d{2})?")


def build_chart(columns, rows):
    """Return (chart or None, rows); date series come back sorted."""
    if len(columns) != 2 or len(rows) < 2:
        return None, rows

    def numeric(i):
        return all(isinstance(r[i], (int, float)) or r[i] is None for r in rows)

    nums = [i for i in (0, 1) if numeric(i)]
    if len(nums) != 1:
        return None, rows
    y, x = nums[0], 1 - nums[0]
    chart = {"x": columns[x], "y": columns[y]}
    if all(isinstance(r[x], str) and DATE_RE.fullmatch(r[x]) for r in rows):
        return {"type": "line", **chart}, sorted(rows, key=lambda r: r[x])
    if len(rows) <= 30:
        return {"type": "bar", **chart}, rows
    return None, rows
