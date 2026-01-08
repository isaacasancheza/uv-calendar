#!/usr/bin/env -S uv run
"""
Generate an .ics calendar from a JSON file of dated events.

Timezone:
- All events are created using America/Mexico_City.

Behavior:
- Events are ALL-DAY.
- No +1 day adjustment on end_date.
- Event names are prefixed with: 📚 <nombre>.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import date, datetime, time
from pathlib import Path
from typing import Any, Iterable
from zoneinfo import ZoneInfo

from ics import Calendar, Event

TZ = ZoneInfo('America/Mexico_City')
EVENT_PREFIX = '📚 '


@dataclass(frozen=True)
class JsonEvent:
    """Typed representation of an event loaded from JSON."""

    name: str
    start_date: date
    end_date: date


def _parse_iso_date(value: str, field_name: str) -> date:
    """Parse an ISO date (YYYY-MM-DD) into a date object."""
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(
            f'Fecha inválida en "{field_name}": "{value}". Usa YYYY-MM-DD.'
        ) from exc


def _load_events(json_path: Path) -> list[JsonEvent]:
    """Load and validate events from a JSON file."""
    try:
        data: dict[str, Any] = json.loads(json_path.read_text(encoding='utf-8'))
    except FileNotFoundError as exc:
        raise FileNotFoundError(f'No se encontró el archivo: {json_path}') from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f'El JSON no es válido: {exc}') from exc

    raw_events = data.get('events')
    if not isinstance(raw_events, list):
        raise ValueError('El JSON debe contener una lista en la clave "events".')

    events: list[JsonEvent] = []
    for i, item in enumerate(raw_events):
        if not isinstance(item, dict):
            raise ValueError(f'events[{i}] debe ser un objeto.')

        name = item.get('name')
        start = item.get('start_date')
        end = item.get('end_date')

        if not isinstance(name, str) or not name.strip():
            raise ValueError(f'events[{i}].name debe ser un string no vacío.')
        if not isinstance(start, str):
            raise ValueError(f'events[{i}].start_date debe ser un string YYYY-MM-DD.')
        if not isinstance(end, str):
            raise ValueError(f'events[{i}].end_date debe ser un string YYYY-MM-DD.')

        start_d = _parse_iso_date(start, f'events[{i}].start_date')
        end_d = _parse_iso_date(end, f'events[{i}].end_date')

        if end_d < start_d:
            raise ValueError(f'events[{i}] tiene end_date antes de start_date.')

        events.append(
            JsonEvent(
                name=name.strip(),
                start_date=start_d,
                end_date=end_d,
            )
        )

    return events


def _to_all_day_event(e: JsonEvent) -> Event:
    """
    Convert a JsonEvent to an ALL-DAY ICS Event.

    The event name is prefixed with 📚.
    """
    ev = Event()
    ev.name = f'{EVENT_PREFIX}{e.name}'

    ev.begin = datetime.combine(e.start_date, time.min, tzinfo=TZ)
    ev.end = datetime.combine(e.end_date, time.min, tzinfo=TZ)

    ev.make_all_day()
    return ev


def _write_calendar(events: Iterable[JsonEvent], output_path: Path) -> int:
    """Build and write the ICS calendar to disk."""
    cal = Calendar()
    count = 0

    for e in events:
        cal.events.add(_to_all_day_event(e))
        count += 1

    output_path.write_text(str(cal), encoding='utf-8')
    return count


def _build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    p = argparse.ArgumentParser(
        prog='json_to_ics',
        description='Convierte un JSON de eventos a un calendario .ics (ALL-DAY, America/Mexico_City).',
    )
    p.add_argument('json_file', type=Path, help='Ruta al archivo JSON de entrada.')
    p.add_argument(
        '-o',
        '--output',
        type=Path,
        default=None,
        help='Ruta del archivo .ics de salida (por defecto: mismo nombre que el JSON).',
    )
    return p


def main() -> int:
    """CLI entrypoint."""
    args = _build_parser().parse_args()

    json_path: Path = args.json_file
    out_path: Path = args.output or json_path.with_suffix('.ics')

    events = _load_events(json_path)
    count = _write_calendar(events, out_path)

    print(f'Tu calendario se generó correctamente: "{out_path}" ({count} eventos).')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
