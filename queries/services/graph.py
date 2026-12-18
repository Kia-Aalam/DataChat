import re
import sqlite3
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from .chart import build_chart
from .llm import SYSTEM, parse_reply
from .sql_runner import json_safe, run_query

MAX_ATTEMPTS = 3


class State(TypedDict, total=False):
    question: str
    schema: str
    sql: str
    error: str
    attempts: int
    result: Any
    refusal: str
    chart: Any


def build_schema(columns, db_path):
    lines = []
    for c in columns:
        name = '"' + c["name"].replace('"', '""') + '"'
        _, rows, _ = run_query(db_path, f"SELECT DISTINCT {name} FROM data WHERE {name} IS NOT NULL LIMIT 3", 3)
        samples = [str(r[0])[:50] for r in rows]
        lines.append(f"{name} {c['type']} (original: {c['original_name'][:50]!r}, samples: {samples!r})")
    return "\n".join(lines)


def run_graph(client, question, columns, db_path, ui_language):
    def generate_sql(state):
        system = SYSTEM.format(schema=state["schema"], ui_language=ui_language)
        user = state["question"]
        if state.get("error"):
            user += f"\n\nPrevious query:\n{state.get('sql', '')}\nError: {state['error']}\nFix it."
        update = {"attempts": state["attempts"] + 1, "error": ""}
        try:
            reply = parse_reply(client.complete(system, user))
        except ValueError as exc:
            return {**update, "error": str(exc)}
        if reply.get("sql"):
            return {**update, "sql": str(reply["sql"]).strip()}
        return {**update, "refusal": str(reply.get("refusal"))}

    def validate(state):
        sql = state["sql"].rstrip().rstrip(";")
        bare = re.sub(r"'[^']*'|\"[^\"]*\"", "", sql)
        if not re.match(r"(?is)\s*(select|with)\b", sql) or ";" in bare:
            return {"error": "Only a single SELECT or WITH statement is allowed."}
        return {"sql": sql}

    def execute(state):
        try:
            columns_, rows, truncated = run_query(db_path, state["sql"])
        except (sqlite3.Error, sqlite3.Warning, ValueError, OverflowError) as exc:
            return {"error": str(exc)}
        rows = [[json_safe(v) for v in row] for row in rows]
        return {"result": {"columns": columns_, "rows": rows, "truncated": truncated}}

    def chart(state):
        result = state["result"]
        spec, rows = build_chart(result["columns"], result["rows"])
        return {"chart": spec, "result": {**result, "rows": rows}}

    def retry_or_stop(state):
        return "generate_sql" if state["attempts"] < MAX_ATTEMPTS else END

    def after_generate(state):
        if state.get("refusal"):
            return END
        return retry_or_stop(state) if state.get("error") else "validate"

    graph = StateGraph(State)
    for name, node in (("generate_sql", generate_sql), ("validate", validate),
                       ("execute", execute), ("build_chart", chart)):
        graph.add_node(name, node)
    graph.add_edge(START, "generate_sql")
    graph.add_conditional_edges("generate_sql", after_generate, ["generate_sql", "validate", END])
    graph.add_conditional_edges(
        "validate", lambda s: retry_or_stop(s) if s.get("error") else "execute",
        ["generate_sql", "execute", END])
    graph.add_conditional_edges(
        "execute", lambda s: retry_or_stop(s) if s.get("error") else "build_chart",
        ["generate_sql", "build_chart", END])
    graph.add_edge("build_chart", END)
    return graph.compile().invoke(
        {"question": question, "schema": build_schema(columns, db_path), "attempts": 0})
