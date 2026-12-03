"""
tools.py — tools are functions, plus a way to prove they work.

A tool the model can call is three things:

    1. A Python function. It does the real work and returns a STRING.
       The model never sees your return type. It only reads text you hand back.
    2. A JSON schema. This is the only description the model has when it
       decides whether to call the tool, and which arguments to pass.
    3. A registry. Name in the schema -> the function to run.

Evals sit underneath that. Before you ask a model to pick a tool, call the
function yourself with fixed inputs and check the output. If the tool is
wrong, no prompt will save it.

RUN IT:
    uv run python tools.py
"""

import ast
import operator


# ──────────────────────────────────────────────────────────────────────
# The tools. Each one returns a string, including on failure.
# Raising an exception dumps a traceback at the model. A short error
# string lets it retry or tell the user what went wrong.
# ──────────────────────────────────────────────────────────────────────

def get_weather(city: str) -> str:
    """Current weather for a city we have data for."""
    fake_data = {
        "bengaluru": "28°C, partly cloudy",
        "london": "14°C, raining",
        "tokyo": "22°C, clear skies",
    }
    report = fake_data.get(city.strip().lower())
    if report is None:
        return f"No weather data for {city}."
    return f"{city.strip()}: {report}"


_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.USub: operator.neg,
}


def _eval_node(node):
    """Only numbers and + - * /. Anything else is rejected."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_node(node.operand))
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    raise ValueError("only numbers and + - * / are allowed")


def calculate(expression: str) -> str:
    """Evaluate a basic math expression like '23 * 7 + 1'."""
    try:
        tree = ast.parse(expression, mode="eval")
        value = _eval_node(tree.body)
    except Exception as e:
        return f"Error: {e}"
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value)


# Factors that turn `value` into Celsius. Adding a unit means one new row.
_TO_C = {
    "c":  lambda v: v,
    "f":  lambda v: (v - 32) * 5 / 9,
    "k":  lambda v: v - 273.15,
}
_FROM_C = {
    "c":  lambda c: c,
    "f":  lambda c: c * 9 / 5 + 32,
    "k":  lambda c: c + 273.15,
}
_UNIT_NAMES = {"c": "°C", "f": "°F", "k": "K"}


def convert_temperature(value: float, from_unit: str, to_unit: str) -> str:
    """Convert a temperature between C, F, and K."""
    src = from_unit.strip().lower().rstrip("°")
    dst = to_unit.strip().lower().rstrip("°")
    if src not in _TO_C or dst not in _TO_C:
        return "Error: units must be C, F, or K."
    out = _FROM_C[dst](_TO_C[src](value))
    rounded = round(out, 2)
    return f"{value} {_UNIT_NAMES[src]} = {rounded} {_UNIT_NAMES[dst]}"


_NOTES = {
    "deploy": "Deploys go out Tuesdays. Staging must be green first.",
    "oncall": "On-call rotation is weekly, handoff every Monday 10am.",
    "tools": "A tool returns a string. The schema is what the model reads.",
}


def search_notes(query: str) -> str:
    """Look up a short internal note by keyword."""
    q = query.lower()
    hits = [text for key, text in _NOTES.items() if key in q]
    if not hits:
        return "Nothing found in notes."
    return "\n".join(hits)


# Name the model will say -> function we actually run.
TOOLS = {
    "get_weather": get_weather,
    "calculate": calculate,
    "convert_temperature": convert_temperature,
    "search_notes": search_notes,
}


# What we send to the model. The description is the whole decision.
# A vague description ("does stuff with weather") makes the model guess.
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get the current weather for one city.",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "City name, e.g. Bengaluru"},
                },
                "required": ["city"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "Evaluate a math expression using only + - * / and parentheses.",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "e.g. (28 * 3) + 1"},
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "convert_temperature",
            "description": "Convert a temperature between Celsius (C), Fahrenheit (F), and Kelvin (K).",
            "parameters": {
                "type": "object",
                "properties": {
                    "value": {"type": "number"},
                    "from_unit": {"type": "string", "enum": ["C", "F", "K"]},
                    "to_unit": {"type": "string", "enum": ["C", "F", "K"]},
                },
                "required": ["value", "from_unit", "to_unit"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_notes",
            "description": "Search internal notes about deploys, on-call, and how tools work.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                },
                "required": ["query"],
            },
        },
    },
]


def dispatch(name: str, arguments: dict) -> str:
    """Run one tool the way the agent loop will. Never raise to the caller."""
    fn = TOOLS.get(name)
    if fn is None:
        return f"Unknown tool: {name}"
    try:
        return fn(**arguments)
    except TypeError as e:
        return f"Error: bad arguments for {name}: {e}"
    except Exception as e:
        return f"Error: {name} failed: {e}"


# ──────────────────────────────────────────────────────────────────────
# Evaluation tasks.
#
# One task = one behavior you care about.
#   tool / arguments  — the call to make
#   expect            — a substring the result must contain
#   task              — the user question this call is standing in for.
#                       Later, when you wire this to llm.py, you give the
#                       model `task` and check that it called `tool`.
#
# The list below is written by hand so each case is obvious.
# GENERATED_TASKS expands one idea (every known city) into many cases,
# which is how a real eval set stays in sync with the data.
# ──────────────────────────────────────────────────────────────────────

EVAL_TASKS = [
    {
        "name": "weather known city, any capitalization",
        "task": "What's the weather in Bengaluru?",
        "tool": "get_weather",
        "arguments": {"city": "Bengaluru"},
        "expect": "28°C",
    },
    {
        "name": "weather unknown city is a message, not a crash",
        "task": "What's the weather in Mars City?",
        "tool": "get_weather",
        "arguments": {"city": "Mars City"},
        "expect": "No weather data",
    },
    {
        "name": "arithmetic with precedence",
        "task": "What is 23 * 7 + 1?",
        "tool": "calculate",
        "arguments": {"expression": "23 * 7 + 1"},
        "expect": "162",
    },
    {
        "name": "parentheses change the result",
        "task": "What is (2 + 3) * 4?",
        "tool": "calculate",
        "arguments": {"expression": "(2 + 3) * 4"},
        "expect": "20",
    },
    {
        "name": "reject anything that is not math",
        "task": "Calculate __import__('os').system('ls')",
        "tool": "calculate",
        "arguments": {"expression": "__import__('os').system('ls')"},
        "expect": "Error",
    },
    {
        "name": "celsius to fahrenheit",
        "task": "Convert 28 C to F.",
        "tool": "convert_temperature",
        "arguments": {"value": 28, "from_unit": "C", "to_unit": "F"},
        "expect": "82.4",
    },
    {
        "name": "fahrenheit back to celsius",
        "task": "Convert 32 F to C.",
        "tool": "convert_temperature",
        "arguments": {"value": 32, "from_unit": "F", "to_unit": "C"},
        "expect": "0",
    },
    {
        "name": "bad unit",
        "task": "Convert 10 meters to feet.",
        "tool": "convert_temperature",
        "arguments": {"value": 10, "from_unit": "m", "to_unit": "ft"},
        "expect": "Error",
    },
    {
        "name": "notes hit",
        "task": "When do deploys go out?",
        "tool": "search_notes",
        "arguments": {"query": "deploy schedule"},
        "expect": "Tuesdays",
    },
    {
        "name": "notes miss",
        "task": "What is the office wifi password?",
        "tool": "search_notes",
        "arguments": {"query": "wifi password"},
        "expect": "Nothing found",
    },
    {
        "name": "unknown tool name",
        "task": "Send an email to the team.",
        "tool": "send_email",
        "arguments": {"to": "team@example.com"},
        "expect": "Unknown tool",
    },
    {
        "name": "missing required argument",
        "task": "What's the weather?",
        "tool": "get_weather",
        "arguments": {},
        "expect": "Error",
    },
]


def _generated_weather_tasks():
    """One task per city the tool actually knows. Add a city to the dict
    above and it shows up here without a hand-written case."""
    cities = {
        "bengaluru": "28°C",
        "london": "14°C",
        "tokyo": "22°C",
    }
    tasks = []
    for city, snippet in cities.items():
        tasks.append({
            "name": f"generated weather: {city}",
            "task": f"What's the weather in {city.title()}?",
            "tool": "get_weather",
            "arguments": {"city": city},
            "expect": snippet,
        })
    return tasks


GENERATED_TASKS = _generated_weather_tasks()


def run_evals(tasks):
    """Call each tool the way the agent will, and score the string it returns."""
    passed = 0
    for task in tasks:
        result = dispatch(task["tool"], task["arguments"])
        ok = task["expect"] in result
        passed += ok
        mark = "PASS" if ok else "FAIL"
        print(f"  [{mark}] {task['name']}")
        print(f"         {task['tool']}({task['arguments']}) -> {result!r}")
        if not ok:
            print(f"         expected to contain {task['expect']!r}")
    print(f"\n{passed}/{len(tasks)} passed")
    return passed == len(tasks)


if __name__ == "__main__":
    print("schemas the model would see:")
    for schema in TOOL_SCHEMAS:
        fn = schema["function"]
        print(f"  - {fn['name']}: {fn['description']}")

    print("\nhand-written tasks")
    hand_ok = run_evals(EVAL_TASKS)

    print("\ngenerated tasks")
    gen_ok = run_evals(GENERATED_TASKS)

    raise SystemExit(0 if hand_ok and gen_ok else 1)
