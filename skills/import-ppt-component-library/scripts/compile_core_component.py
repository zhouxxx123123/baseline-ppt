#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Compile original core PPT components to HTML or editable PPTX operation plans."""

from __future__ import annotations

import argparse
import html
import json
import math
import sys
from pathlib import Path
from typing import Any


COMPONENT_VERSION = "1.0.0"
COMPONENT_IDS = {
    "metric-card",
    "trend-line",
    "comparison-bars",
    "process-flow",
    "architecture-map",
    "org-chart",
    "timeline",
}


class ComponentInputError(ValueError):
    """Raised when semantic component input is invalid."""


def _text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ComponentInputError(f"{label} must be a non-empty string")
    return value.strip()


def _items(value: Any, label: str, *, minimum: int = 1, maximum: int | None = None) -> list[Any]:
    if not isinstance(value, list) or len(value) < minimum:
        raise ComponentInputError(f"{label} must contain at least {minimum} item(s)")
    if maximum is not None and len(value) > maximum:
        raise ComponentInputError(f"{label} supports at most {maximum} item(s)")
    return value


def _records(value: Any, label: str, *, maximum: int | None = None) -> list[dict[str, Any]]:
    items = _items(value, label, maximum=maximum)
    if not all(isinstance(item, dict) for item in items):
        raise ComponentInputError(f"{label} must be an array of objects")
    return items


def _number(value: Any, label: str) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
        raise ComponentInputError(f"{label} must be a finite number")
    return float(value)


def _unique_ids(records: list[dict[str, Any]], label: str) -> list[str]:
    ids = [_text(item.get("id"), f"{label}[{index}].id") for index, item in enumerate(records)]
    if len(ids) != len(set(ids)):
        raise ComponentInputError(f"{label} contains duplicate ids")
    return ids


def _validate_edges(
    edges: Any,
    node_ids: set[str],
    label: str,
    *,
    maximum: int,
) -> list[dict[str, Any]]:
    if edges is None:
        return []
    if not isinstance(edges, list):
        raise ComponentInputError(f"{label} must be an array")
    if len(edges) > maximum:
        raise ComponentInputError(f"{label} supports at most {maximum} item(s)")
    result: list[dict[str, Any]] = []
    for index, edge in enumerate(edges):
        if not isinstance(edge, dict):
            raise ComponentInputError(f"{label}[{index}] must be an object")
        source = _text(edge.get("from"), f"{label}[{index}].from")
        target = _text(edge.get("to"), f"{label}[{index}].to")
        if source not in node_ids or target not in node_ids:
            raise ComponentInputError(f"{label}[{index}] references an unknown node")
        result.append(edge)
    return result


def _escape(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _token(name: str) -> dict[str, str]:
    return {"token": name}


def _text_op(op_id: str, text_value: str, x: float, y: float, w: float, h: float, role: str) -> dict[str, Any]:
    return {
        "id": op_id,
        "op": "text",
        "text": text_value,
        "box": {"x": round(x, 3), "y": round(y, 3), "w": round(w, 3), "h": round(h, 3)},
        "role": role,
        "style": {"color": _token("colors.text"), "fontFamily": _token("typography.body")},
        "editable": True,
    }


def _shape_op(op_id: str, x: float, y: float, w: float, h: float, role: str = "surface") -> dict[str, Any]:
    return {
        "id": op_id,
        "op": "shape",
        "shape": "round-rect",
        "box": {"x": round(x, 3), "y": round(y, 3), "w": round(w, 3), "h": round(h, 3)},
        "role": role,
        "style": {
            "fill": _token("colors.surface"),
            "line": _token("colors.muted"),
            "radius": _token("radii.card"),
        },
        "editable": True,
    }


def _connector_op(op_id: str, source: str, target: str, label: str | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {
        "id": op_id,
        "op": "connector",
        "from": source,
        "to": target,
        "style": {"line": _token("colors.muted"), "endArrow": "triangle"},
        "editable": True,
    }
    if label:
        result["label"] = label
    return result


def _validate_metric(props: dict[str, Any]) -> dict[str, Any]:
    value = props.get("value")
    if not isinstance(value, (int, float, str)) or isinstance(value, bool):
        raise ComponentInputError("value must be a number or display string")
    trend = props.get("trend", "neutral")
    if trend not in {"up", "down", "neutral"}:
        raise ComponentInputError("trend must be up, down, or neutral")
    return {
        "value": value,
        "label": _text(props.get("label"), "label"),
        "unit": str(props.get("unit", "")),
        "trend": trend,
        "comparison": str(props.get("comparison", "")),
        "source": str(props.get("source", "")),
    }


def _validate_chart(props: dict[str, Any], *, bars: bool) -> dict[str, Any]:
    categories = [_text(item, f"categories[{index}]") for index, item in enumerate(_items(props.get("categories"), "categories", maximum=24))]
    series = _records(props.get("series"), "series", maximum=8)
    normalized: list[dict[str, Any]] = []
    for index, item in enumerate(series):
        name = _text(item.get("name"), f"series[{index}].name")
        values = _items(item.get("values"), f"series[{index}].values", minimum=len(categories), maximum=len(categories))
        normalized.append({"name": name, "values": [_number(value, f"series[{index}].values") for value in values]})
    orientation = props.get("orientation", "vertical")
    if bars and orientation not in {"vertical", "horizontal"}:
        raise ComponentInputError("orientation must be vertical or horizontal")
    return {
        "categories": categories,
        "series": normalized,
        "title": str(props.get("title", "")),
        "source": str(props.get("source", "")),
        "orientation": orientation,
        "showLegend": bool(props.get("showLegend", len(series) > 1)),
    }


def _validate_process(props: dict[str, Any]) -> dict[str, Any]:
    nodes = _records(props.get("nodes"), "nodes", maximum=12)
    node_ids = _unique_ids(nodes, "nodes")
    normalized_nodes = []
    for index, node in enumerate(nodes):
        normalized_nodes.append({
            "id": node_ids[index],
            "label": _text(node.get("label"), f"nodes[{index}].label"),
            "description": str(node.get("description", "")),
            "status": str(node.get("status", "default")),
            "stage": str(node.get("stage", "")),
        })
    direction = props.get("direction", "horizontal")
    if direction not in {"horizontal", "vertical"}:
        raise ComponentInputError("direction must be horizontal or vertical")
    return {
        "nodes": normalized_nodes,
        "edges": _validate_edges(props.get("edges"), set(node_ids), "edges", maximum=18),
        "direction": direction,
        "title": str(props.get("title", "")),
        "annotations": props.get("annotations", []),
    }


def _validate_architecture(props: dict[str, Any]) -> dict[str, Any]:
    layers = [_text(item, f"layers[{index}]") for index, item in enumerate(_items(props.get("layers"), "layers", maximum=8))]
    systems = _records(props.get("systems"), "systems", maximum=24)
    system_ids = _unique_ids(systems, "systems")
    normalized = []
    for index, system in enumerate(systems):
        layer = _text(system.get("layer"), f"systems[{index}].layer")
        if layer not in layers:
            raise ComponentInputError(f"systems[{index}].layer is not declared in layers")
        normalized.append({
            "id": system_ids[index],
            "label": _text(system.get("label"), f"systems[{index}].label"),
            "layer": layer,
            "description": str(system.get("description", "")),
            "status": str(system.get("status", "default")),
        })
    return {
        "layers": layers,
        "systems": normalized,
        "interfaces": _validate_edges(props.get("interfaces"), set(system_ids), "interfaces", maximum=36),
        "title": str(props.get("title", "")),
        "boundaries": props.get("boundaries", []),
    }


def _validate_org(props: dict[str, Any]) -> dict[str, Any]:
    people = _records(props.get("people"), "people", maximum=31)
    people_ids = _unique_ids(people, "people")
    normalized = []
    for index, person in enumerate(people):
        normalized.append({
            "id": people_ids[index],
            "name": _text(person.get("name"), f"people[{index}].name"),
            "title": str(person.get("title", "")),
            "team": str(person.get("team", "")),
            "status": str(person.get("status", "active")),
        })
    lines = _validate_edges(props.get("reportingLines"), set(people_ids), "reportingLines", maximum=40)
    if any(edge["from"] == edge["to"] for edge in lines):
        raise ComponentInputError("reportingLines cannot contain self-references")
    return {"people": normalized, "reportingLines": lines, "title": str(props.get("title", ""))}


def _validate_timeline(props: dict[str, Any]) -> dict[str, Any]:
    events = _records(props.get("events"), "events", maximum=12)
    event_ids = _unique_ids(events, "events")
    normalized = []
    for index, event in enumerate(events):
        normalized.append({
            "id": event_ids[index],
            "date": _text(event.get("date"), f"events[{index}].date"),
            "label": _text(event.get("label"), f"events[{index}].label"),
            "description": str(event.get("description", "")),
            "status": str(event.get("status", "planned")),
        })
    direction = props.get("direction", "horizontal")
    if direction not in {"horizontal", "vertical"}:
        raise ComponentInputError("direction must be horizontal or vertical")
    return {"events": normalized, "direction": direction, "title": str(props.get("title", ""))}


def normalize_props(component_id: str, props: Any) -> dict[str, Any]:
    if component_id not in COMPONENT_IDS:
        raise ComponentInputError(f"unknown component {component_id!r}")
    if not isinstance(props, dict):
        raise ComponentInputError("props must be an object")
    if component_id == "metric-card":
        return _validate_metric(props)
    if component_id == "trend-line":
        return _validate_chart(props, bars=False)
    if component_id == "comparison-bars":
        return _validate_chart(props, bars=True)
    if component_id == "process-flow":
        return _validate_process(props)
    if component_id == "architecture-map":
        return _validate_architecture(props)
    if component_id == "org-chart":
        return _validate_org(props)
    return _validate_timeline(props)


def _html_metric(props: dict[str, Any]) -> str:
    trend_symbol = {"up": "↗", "down": "↘", "neutral": "→"}[props["trend"]]
    return (
        '<article class="ppt-metric-card" data-component="metric-card" role="group" '
        f'aria-label="{_escape(props["label"])}: {_escape(props["value"])}{_escape(props["unit"])}">'
        f'<p class="ppt-metric-label">{_escape(props["label"])}</p>'
        f'<p class="ppt-metric-value"><strong>{_escape(props["value"])}</strong><span>{_escape(props["unit"])}</span></p>'
        f'<p class="ppt-metric-trend" data-trend="{props["trend"]}">{trend_symbol} {_escape(props["comparison"])}</p>'
        f'<p class="ppt-source">{_escape(props["source"])}</p></article>'
    )


def _html_chart(component_id: str, props: dict[str, Any]) -> str:
    chart_type = "bar" if component_id == "comparison-bars" else "line"
    payload = _escape(json.dumps({"categories": props["categories"], "series": props["series"]}, ensure_ascii=False))
    legend = "".join(f"<li>{_escape(item['name'])}</li>" for item in props["series"])
    values = [value for series in props["series"] for value in series["values"]]
    low = min(values + ([0.0] if component_id == "comparison-bars" else []))
    high = max(values + ([0.0] if component_id == "comparison-bars" else []))
    if math.isclose(low, high):
        low -= 1.0
        high += 1.0
    plot_x, plot_y, plot_w, plot_h = 70.0, 25.0, 880.0, 350.0
    palette = ["var(--ppt-chart-1)", "var(--ppt-chart-2)", "var(--ppt-chart-3)", "var(--ppt-chart-4)"]
    graphics: list[str] = [
        f'<line x1="{plot_x}" y1="{plot_y + plot_h}" x2="{plot_x + plot_w}" y2="{plot_y + plot_h}" class="ppt-chart-axis"/>',
        f'<line x1="{plot_x}" y1="{plot_y}" x2="{plot_x}" y2="{plot_y + plot_h}" class="ppt-chart-axis"/>',
    ]
    count = len(props["categories"])
    if component_id == "trend-line":
        for series_index, series in enumerate(props["series"]):
            points = []
            for index, value in enumerate(series["values"]):
                x = plot_x + index * (plot_w / max(1, count - 1))
                y = plot_y + plot_h - ((value - low) / (high - low)) * plot_h
                points.append(f"{x:.2f},{y:.2f}")
            graphics.append(
                f'<polyline points="{" ".join(points)}" fill="none" stroke="{palette[series_index % len(palette)]}" '
                'stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
            )
    elif props["orientation"] == "vertical":
        group_w = plot_w / count
        bar_w = group_w * 0.72 / len(props["series"])
        zero_y = plot_y + plot_h - ((0.0 - low) / (high - low)) * plot_h
        for category_index in range(count):
            for series_index, series in enumerate(props["series"]):
                value = series["values"][category_index]
                value_y = plot_y + plot_h - ((value - low) / (high - low)) * plot_h
                y = min(value_y, zero_y)
                height = max(1.0, abs(zero_y - value_y))
                x = plot_x + category_index * group_w + group_w * 0.14 + series_index * bar_w
                graphics.append(
                    f'<rect x="{x:.2f}" y="{y:.2f}" width="{bar_w:.2f}" height="{height:.2f}" '
                    f'fill="{palette[series_index % len(palette)]}" rx="5"/>'
                )
    else:
        group_h = plot_h / count
        bar_h = group_h * 0.72 / len(props["series"])
        zero_x = plot_x + ((0.0 - low) / (high - low)) * plot_w
        for category_index in range(count):
            for series_index, series in enumerate(props["series"]):
                value = series["values"][category_index]
                value_x = plot_x + ((value - low) / (high - low)) * plot_w
                x = min(value_x, zero_x)
                width = max(1.0, abs(zero_x - value_x))
                y = plot_y + category_index * group_h + group_h * 0.14 + series_index * bar_h
                graphics.append(
                    f'<rect x="{x:.2f}" y="{y:.2f}" width="{width:.2f}" height="{bar_h:.2f}" '
                    f'fill="{palette[series_index % len(palette)]}" rx="5"/>'
                )
    svg = '<svg class="ppt-chart-visual" viewBox="0 0 1000 410" aria-hidden="true">' + "".join(graphics) + "</svg>"
    rows = "".join(
        f'<tr><th>{_escape(category)}</th>'
        + "".join(f"<td>{_escape(series['values'][index])}</td>" for series in props["series"])
        + "</tr>"
        for index, category in enumerate(props["categories"])
    )
    return (
        f'<figure class="ppt-chart ppt-chart-{chart_type}" data-component="{component_id}" '
        f'data-chart="{payload}" role="img" aria-label="{_escape(props["title"] or component_id)}">'
        f'<figcaption>{_escape(props["title"])}</figcaption>{svg}<ul class="ppt-legend">{legend}</ul>'
        f'<table class="ppt-chart-data" aria-label="Editable chart data"><tbody>{rows}</tbody></table>'
        f'<p class="ppt-source">{_escape(props["source"])}</p></figure>'
    )


def _html_flow(component_id: str, props: dict[str, Any]) -> str:
    if component_id == "process-flow":
        records, edges, label_key = props["nodes"], props["edges"], "label"
    elif component_id == "architecture-map":
        records, edges, label_key = props["systems"], props["interfaces"], "label"
    elif component_id == "org-chart":
        records, edges, label_key = props["people"], props["reportingLines"], "name"
    else:
        records, edges, label_key = props["events"], [], "label"
    cards = "".join(
        f'<li data-node-id="{_escape(item["id"])}"><strong>{_escape(item[label_key])}</strong>'
        f'<span>{_escape(item.get("description") or item.get("title") or item.get("date") or "")}</span></li>'
        for item in records
    )
    relations = "".join(
        f'<li data-from="{_escape(edge["from"])}" data-to="{_escape(edge["to"])}">'
        f'{_escape(edge["from"])} → {_escape(edge["to"])}</li>' for edge in edges
    )
    return (
        f'<section class="ppt-diagram" data-component="{component_id}" role="group" '
        f'aria-label="{_escape(props.get("title") or component_id)}">'
        f'<h3>{_escape(props.get("title", ""))}</h3><ol class="ppt-diagram-nodes">{cards}</ol>'
        f'<ul class="ppt-diagram-relations" aria-label="Relationships">{relations}</ul></section>'
    )


def compile_html(component_id: str, props: dict[str, Any]) -> dict[str, Any]:
    if component_id == "metric-card":
        markup = _html_metric(props)
        reading_order = ["label", "value", "trend", "source"]
    elif component_id in {"trend-line", "comparison-bars"}:
        markup = _html_chart(component_id, props)
        reading_order = ["title", "legend", "data", "source"]
    else:
        markup = _html_flow(component_id, props)
        reading_order = ["title", "nodes", "relationships"]
    return {
        "kind": "html-fragment",
        "implementation": f"core.html.{component_id}",
        "markup": markup,
        "stylesheet": "assets/core-component-styles.css",
        "styleContract": "style-pack-css-variables",
        "readingOrder": reading_order,
    }


def _pptx_metric(props: dict[str, Any], width: float, height: float) -> list[dict[str, Any]]:
    value_text = f'{props["value"]}{props["unit"]}'
    operations = [
        _shape_op("surface", 0, 0, width, height),
        _text_op("label", props["label"], 0.25, 0.18, width - 0.5, 0.3, "label"),
        _text_op("value", value_text, 0.25, 0.55, width - 0.5, 0.58, "metric-value"),
    ]
    if props["comparison"]:
        operations.append(_text_op("comparison", props["comparison"], 0.25, height - 0.55, width - 0.5, 0.25, "callout"))
    if props["source"]:
        operations.append(_text_op("source", props["source"], 0.25, height - 0.28, width - 0.5, 0.18, "citation"))
    return operations


def _pptx_chart(component_id: str, props: dict[str, Any], width: float, height: float) -> list[dict[str, Any]]:
    chart_type = "line" if component_id == "trend-line" else ("bar" if props["orientation"] == "horizontal" else "column")
    operations: list[dict[str, Any]] = []
    top = 0.45 if props["title"] else 0.1
    if props["title"]:
        operations.append(_text_op("title", props["title"], 0, 0, width, 0.35, "title"))
    operations.append({
        "id": "chart",
        "op": "chart",
        "chartType": chart_type,
        "box": {"x": 0, "y": top, "w": width, "h": max(0.8, height - top - 0.25)},
        "categories": props["categories"],
        "series": props["series"],
        "showLegend": props["showLegend"],
        "style": {"palette": _token("charts.categorical"), "axis": _token("colors.muted")},
        "editable": True,
        "dataEditable": True,
    })
    if props["source"]:
        operations.append(_text_op("source", props["source"], 0, height - 0.2, width, 0.18, "citation"))
    return operations


def _pptx_process(props: dict[str, Any], width: float, height: float) -> list[dict[str, Any]]:
    nodes = props["nodes"]
    horizontal = props["direction"] == "horizontal"
    operations: list[dict[str, Any]] = []
    node_w = min(2.1, (width - 0.3 * (len(nodes) - 1)) / len(nodes)) if horizontal else min(3.2, width * 0.72)
    node_h = min(1.05, (height - 0.24 * (len(nodes) - 1)) / len(nodes)) if not horizontal else min(1.3, height * 0.55)
    for index, node in enumerate(nodes):
        x = index * (node_w + 0.3) if horizontal else (width - node_w) / 2
        y = (height - node_h) / 2 if horizontal else index * (node_h + 0.24)
        operations.extend([
            _shape_op(f'node-{node["id"]}', x, y, node_w, node_h, "process-node"),
            _text_op(f'label-{node["id"]}', node["label"], x + 0.12, y + 0.12, node_w - 0.24, 0.28, "label"),
        ])
        if node["description"]:
            operations.append(_text_op(f'description-{node["id"]}', node["description"], x + 0.12, y + 0.45, node_w - 0.24, node_h - 0.55, "body"))
    for index, edge in enumerate(props["edges"]):
        operations.append(_connector_op(f"edge-{index + 1}", f'node-{edge["from"]}', f'node-{edge["to"]}', str(edge.get("label", "")) or None))
    return operations


def _pptx_architecture(props: dict[str, Any], width: float, height: float) -> list[dict[str, Any]]:
    layers = props["layers"]
    band_h = height / len(layers)
    operations: list[dict[str, Any]] = []
    for layer_index, layer in enumerate(layers):
        y = layer_index * band_h
        operations.append(_shape_op(f"layer-{layer_index + 1}", 0, y, width, band_h - 0.06, "architecture-layer"))
        operations.append(_text_op(f"layer-label-{layer_index + 1}", layer, 0.12, y + 0.08, 1.2, 0.25, "label"))
        systems = [item for item in props["systems"] if item["layer"] == layer]
        available_w = max(1.0, width - 1.5)
        card_w = min(2.0, (available_w - 0.15 * max(0, len(systems) - 1)) / max(1, len(systems)))
        for system_index, system in enumerate(systems):
            x = 1.4 + system_index * (card_w + 0.15)
            card_h = min(0.72, band_h - 0.24)
            operations.append(_shape_op(f'system-{system["id"]}', x, y + 0.12, card_w, card_h, "architecture-node"))
            operations.append(_text_op(f'label-{system["id"]}', system["label"], x + 0.08, y + 0.2, card_w - 0.16, card_h - 0.12, "label"))
    for index, edge in enumerate(props["interfaces"]):
        operations.append(_connector_op(f"interface-{index + 1}", f'system-{edge["from"]}', f'system-{edge["to"]}', str(edge.get("label", "")) or None))
    return operations


def _org_depths(people: list[dict[str, Any]], lines: list[dict[str, Any]]) -> dict[str, int]:
    incoming = {person["id"]: 0 for person in people}
    children: dict[str, list[str]] = {person["id"]: [] for person in people}
    for edge in lines:
        incoming[edge["to"]] += 1
        children[edge["from"]].append(edge["to"])
    roots = [person_id for person_id, count in incoming.items() if count == 0]
    if not roots:
        raise ComponentInputError("org-chart must contain at least one root")
    depths = {root: 0 for root in roots}
    queue = list(roots)
    while queue:
        current = queue.pop(0)
        for child in children[current]:
            candidate = depths[current] + 1
            if child in depths and depths[child] <= candidate:
                continue
            depths[child] = candidate
            queue.append(child)
    if len(depths) != len(people):
        raise ComponentInputError("org-chart contains a cycle or disconnected reporting cycle")
    return depths


def _pptx_org(props: dict[str, Any], width: float, height: float) -> list[dict[str, Any]]:
    depths = _org_depths(props["people"], props["reportingLines"])
    levels: dict[int, list[dict[str, Any]]] = {}
    for person in props["people"]:
        levels.setdefault(depths[person["id"]], []).append(person)
    level_h = height / len(levels)
    operations: list[dict[str, Any]] = []
    for depth, people in sorted(levels.items()):
        gap = 0.18
        card_w = min(2.2, (width - gap * max(0, len(people) - 1)) / len(people))
        row_w = len(people) * card_w + max(0, len(people) - 1) * gap
        start_x = (width - row_w) / 2
        for index, person in enumerate(people):
            x = start_x + index * (card_w + gap)
            y = depth * level_h + 0.08
            card_h = min(0.9, level_h - 0.15)
            operations.append(_shape_op(f'person-{person["id"]}', x, y, card_w, card_h, "person-card"))
            operations.append(_text_op(f'name-{person["id"]}', person["name"], x + 0.08, y + 0.1, card_w - 0.16, 0.25, "label"))
            subtitle = " · ".join(item for item in (person["title"], person["team"]) if item)
            if subtitle:
                operations.append(_text_op(f'title-{person["id"]}', subtitle, x + 0.08, y + 0.4, card_w - 0.16, 0.25, "caption"))
    for index, edge in enumerate(props["reportingLines"]):
        operations.append(_connector_op(f"reporting-{index + 1}", f'person-{edge["from"]}', f'person-{edge["to"]}'))
    return operations


def _pptx_timeline(props: dict[str, Any], width: float, height: float) -> list[dict[str, Any]]:
    events = props["events"]
    horizontal = props["direction"] == "horizontal"
    operations: list[dict[str, Any]] = []
    if horizontal:
        y = height * 0.48
        operations.append({"id": "axis", "op": "line", "from": {"x": 0.35, "y": y}, "to": {"x": width - 0.35, "y": y}, "style": {"line": _token("colors.muted")}, "editable": True})
        for index, event in enumerate(events):
            x = 0.5 + index * ((width - 1.0) / max(1, len(events) - 1))
            date_x = max(0.0, min(width - 1.1, x - 0.55))
            label_x = max(0.0, min(width - 1.4, x - 0.7))
            operations.append({"id": f'milestone-{event["id"]}', "op": "shape", "shape": "ellipse", "box": {"x": x - 0.08, "y": y - 0.08, "w": 0.16, "h": 0.16}, "style": {"fill": _token("colors.accent")}, "editable": True})
            operations.append(_text_op(f'date-{event["id"]}', event["date"], date_x, y - 0.72, 1.1, 0.22, "label"))
            operations.append(_text_op(f'label-{event["id"]}', event["label"], label_x, y + 0.2, 1.4, 0.5, "body"))
    else:
        x = width * 0.18
        operations.append({"id": "axis", "op": "line", "from": {"x": x, "y": 0.25}, "to": {"x": x, "y": height - 0.25}, "style": {"line": _token("colors.muted")}, "editable": True})
        for index, event in enumerate(events):
            y = 0.35 + index * ((height - 0.7) / max(1, len(events) - 1))
            operations.append({"id": f'milestone-{event["id"]}', "op": "shape", "shape": "ellipse", "box": {"x": x - 0.08, "y": y - 0.08, "w": 0.16, "h": 0.16}, "style": {"fill": _token("colors.accent")}, "editable": True})
            operations.append(_text_op(f'date-{event["id"]}', event["date"], 0, y - 0.12, x - 0.15, 0.24, "label"))
            operations.append(_text_op(f'label-{event["id"]}', event["label"], x + 0.2, y - 0.2, width - x - 0.25, 0.42, "body"))
    return operations


def compile_pptx(component_id: str, props: dict[str, Any], width: float, height: float) -> dict[str, Any]:
    if width <= 0 or height <= 0:
        raise ComponentInputError("width and height must be greater than zero")
    if component_id == "metric-card":
        operations = _pptx_metric(props, width, height)
    elif component_id in {"trend-line", "comparison-bars"}:
        operations = _pptx_chart(component_id, props, width, height)
    elif component_id == "process-flow":
        operations = _pptx_process(props, width, height)
    elif component_id == "architecture-map":
        operations = _pptx_architecture(props, width, height)
    elif component_id == "org-chart":
        operations = _pptx_org(props, width, height)
    else:
        operations = _pptx_timeline(props, width, height)
    return {
        "kind": "pptx-operation-plan",
        "implementation": f"core.pptx.{component_id}",
        "size": {"width": width, "height": height, "unit": "in"},
        "operations": operations,
        "editability": "semantic",
        "flattenedRegions": [],
    }


def compile_component(
    component_id: str,
    props: Any,
    target: str,
    *,
    width: float = 10.0,
    height: float = 5.2,
) -> dict[str, Any]:
    normalized = normalize_props(component_id, props)
    if target == "html":
        output = compile_html(component_id, normalized)
    elif target == "pptx":
        output = compile_pptx(component_id, normalized, width, height)
    else:
        raise ComponentInputError("target must be html or pptx")
    return {
        "schemaVersion": "1.0",
        "componentId": component_id,
        "componentVersion": COMPONENT_VERSION,
        "target": target,
        "semanticProps": normalized,
        "output": output,
    }


def _read_props(args: argparse.Namespace) -> Any:
    if args.props_file:
        try:
            return json.loads(args.props_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ComponentInputError(f"could not read props file: {exc}") from exc
    try:
        return json.loads(args.props)
    except json.JSONDecodeError as exc:
        raise ComponentInputError(f"--props is not valid JSON: {exc}") from exc


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("component_id", choices=sorted(COMPONENT_IDS))
    parser.add_argument("--target", choices=["html", "pptx"], required=True)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--props", help="Inline JSON props object")
    source.add_argument("--props-file", type=Path, help="Path to a JSON props object")
    parser.add_argument("--width", type=float, default=10.0, help="PPTX plan width in inches")
    parser.add_argument("--height", type=float, default=5.2, help="PPTX plan height in inches")
    args = parser.parse_args()
    try:
        result = compile_component(
            args.component_id,
            _read_props(args),
            args.target,
            width=args.width,
            height=args.height,
        )
    except ComponentInputError as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
