"""Motore matematico per agenti LangChain (SymPy + NumPy)."""

from __future__ import annotations

import ast
import json
import math
import operator
import re
from typing import Any

import numpy as np
import sympy as sp
from sympy import Matrix, N, diff, expand, factor, integrate, limit, simplify, solve, sympify, symbols

_SAFE_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

_SAFE_FUNCS = {
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
    "sum": sum,
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "log": math.log,
    "log10": math.log10,
    "log2": math.log2,
    "exp": math.exp,
    "floor": math.floor,
    "ceil": math.ceil,
    "factorial": math.factorial,
    "gcd": math.gcd,
    "pi": math.pi,
    "e": math.e,
}

_PREFIXES = (
    "solve",
    "diff",
    "integrate",
    "limit",
    "matrix",
    "stats",
    "expand",
    "factor",
    "simplify",
    "numeric",
)


def _safe_eval_arithmetic(expr: str) -> float | int:
    tree = ast.parse(expr.strip(), mode="eval")

    def _eval(node: ast.AST) -> Any:
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _SAFE_OPS:
            return _SAFE_OPS[type(node.op)](_eval(node.left), _eval(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _SAFE_OPS:
            return _SAFE_OPS[type(node.op)](_eval(node.operand))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            name = node.func.id
            if name not in _SAFE_FUNCS or name in {"pi", "e"}:
                raise ValueError(f"Funzione non consentita: {name}")
            args = [_eval(a) for a in node.args]
            return _SAFE_FUNCS[name](*args)
        if isinstance(node, ast.Name) and node.id in {"pi", "e"}:
            return _SAFE_FUNCS[node.id]
        raise ValueError(f"Espressione non supportata: {expr}")

    return _eval(tree)


def _format_result(value: Any) -> str:
    if isinstance(value, (sp.Basic, Matrix)):
        try:
            numeric = complex(N(value))
            if numeric.imag == 0 and value.is_number:
                return str(value)
        except (TypeError, ValueError):
            pass
        return sp.pretty(value)
    if isinstance(value, np.ndarray):
        return np.array2string(value, precision=8)
    if isinstance(value, (list, tuple, dict)):
        return json.dumps(value, ensure_ascii=False, default=str)
    return str(value)


def _split_payload(payload: str) -> list[str]:
    if "|" in payload:
        return [p.strip() for p in payload.split("|")]
    return [p.strip() for p in payload.split(",")]


def _parse_solve(payload: str) -> str:
    if "=" in payload and "|" not in payload and payload.count(",") == 0:
        left, right = payload.split("=", 1)
        var = symbols("x")
        result = solve(sp.Eq(sympify(left.strip()), sympify(right.strip())), var)
        return _format_result(result)

    parts = _split_payload(payload)
    if len(parts) == 1:
        var = symbols("x")
        result = solve(sympify(parts[0]), var)
    else:
        var = symbols(parts[1])
        result = solve(sympify(parts[0]), var)
    return _format_result(result)


def _parse_diff(payload: str) -> str:
    parts = _split_payload(payload)
    expr = sympify(parts[0])
    var = symbols(parts[1]) if len(parts) > 1 else symbols("x")
    order = int(parts[2]) if len(parts) > 2 else 1
    return _format_result(diff(expr, var, order))


def _parse_integrate(payload: str) -> str:
    parts = _split_payload(payload)
    expr = sympify(parts[0])
    var = symbols(parts[1]) if len(parts) > 1 else symbols("x")
    if len(parts) >= 4:
        a, b = sympify(parts[2]), sympify(parts[3])
        return _format_result(integrate(expr, (var, a, b)))
    return _format_result(integrate(expr, var))


def _parse_limit(payload: str) -> str:
    parts = _split_payload(payload)
    expr = sympify(parts[0])
    var = symbols(parts[1])
    point = sympify(parts[2]) if len(parts) > 2 else 0
    return _format_result(limit(expr, var, point))


def _parse_matrix(payload: str) -> str:
    payload = payload.strip()
    if ":" in payload:
        op, data = payload.split(":", 1)
        op = op.strip().lower()
    else:
        op, data = "det", payload

    if op == "mul" and "*" in data:
        left, right = data.split("*", 1)
        m1 = Matrix(eval(left.strip()))
        m2 = Matrix(eval(right.strip()))
        return _format_result(m1 * m2)

    m = Matrix(eval(data.strip()))
    ops = {
        "det": lambda mat: mat.det(),
        "inv": lambda mat: mat.inv(),
        "transpose": lambda mat: mat.T,
        "eigen": lambda mat: mat.eigenvals(),
        "rank": lambda mat: mat.rank(),
    }
    if op not in ops:
        raise ValueError(f"Operazione matriciale sconosciuta: {op}")
    return _format_result(ops[op](m))


def _parse_stats(payload: str) -> str:
    if ":" not in payload:
        raise ValueError("Formato stats: mean:1,2,3 oppure std:1,2,3")
    op, data = payload.split(":", 1)
    op = op.strip().lower()

    if op == "corr":
        a_str, b_str = data.split("|")
        a = np.array(eval(a_str.strip()), dtype=float)
        b = np.array(eval(b_str.strip()), dtype=float)
        return str(float(np.corrcoef(a, b)[0, 1]))

    arr = np.array([float(x) for x in data.split(",")], dtype=float)
    funcs = {
        "mean": np.mean,
        "median": np.median,
        "std": np.std,
        "var": np.var,
        "min": np.min,
        "max": np.max,
        "sum": np.sum,
    }
    if op not in funcs:
        raise ValueError(f"Statistica sconosciuta: {op}")
    return str(funcs[op](arr))


def run_math_query(query: str) -> str:
    """
    Entry point per l'agente.

    Prefissi: solve, diff, integrate, limit, expand, factor, simplify,
    matrix, stats, numeric. Senza prefisso: valutazione SymPy/aritmetica.
    """
    try:
        raw = query.strip()
        if not raw:
            return "Errore: query vuota."

        op = "eval"
        payload = raw
        lower = raw.lower()
        for prefix in _PREFIXES:
            if lower.startswith(f"{prefix}:"):
                op = prefix
                payload = raw[len(prefix) + 1 :].strip()
                break

        handlers = {
            "solve": _parse_solve,
            "diff": _parse_diff,
            "integrate": _parse_integrate,
            "limit": _parse_limit,
            "matrix": _parse_matrix,
            "stats": _parse_stats,
            "expand": lambda p: _format_result(expand(sympify(p))),
            "factor": lambda p: _format_result(factor(sympify(p))),
            "simplify": lambda p: _format_result(simplify(sympify(p))),
            "numeric": lambda p: _format_result(N(sympify(p), 50)),
        }

        if op in handlers:
            return handlers[op](payload)

        try:
            return _format_result(sympify(payload))
        except (sp.SympifyError, TypeError, ValueError):
            return str(_safe_eval_arithmetic(payload))

    except Exception as exc:
        return f"Errore matematico: {exc}"
