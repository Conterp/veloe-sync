
from __future__ import annotations

from datetime import datetime, timedelta, date
from typing import Dict
from zoneinfo import ZoneInfo

from src.config.settings import (
    PIPELINE_TZ,
    PIPELINE_START_DATE,
    PIPELINE_END_DATE,
)


def get_current_semester_period(reference: datetime | None = None) -> Dict[str, str]:
    """
    Calcula o periodo do semestre respeitando os limites configurados.

    - Utiliza o fuso horario definido no .env.
    - Nunca consulta datas anteriores a PIPELINE_START_DATE.
    - Nunca consulta datas posteriores a PIPELINE_END_DATE.
    - Nunca consulta datas futuras.
    - Apos o encerramento de 2026, permanece no ultimo semestre
      configurado, sem migrar automaticamente para 2027.
    - Mantem o formato DD/MM/YYYY esperado pela API Veloe.
    """

    configured_start = date.fromisoformat(PIPELINE_START_DATE)
    configured_end = date.fromisoformat(PIPELINE_END_DATE)

    if configured_start > configured_end:
        raise ValueError(
            "PIPELINE_START_DATE deve ser anterior ou igual a PIPELINE_END_DATE"
        )

    if configured_start.year != configured_end.year:
        raise ValueError(
            "PIPELINE_START_DATE e PIPELINE_END_DATE devem pertencer ao mesmo ano"
        )

    timezone = ZoneInfo(PIPELINE_TZ)

    if reference is None:
        today = datetime.now(timezone)
    elif reference.tzinfo is None:
        today = reference
    else:
        today = reference.astimezone(timezone)

    effective_today = min(today.date(), configured_end)

    if effective_today < configured_start:
        raise ValueError(
            "Periodo configurado ainda nao iniciado. Consulta bloqueada."
        )

    year = effective_today.year
    month = effective_today.month

    if month <= 6:
        semester_start = date(year, 1, 1)
        semester = "1s"
    else:
        semester_start = date(year, 7, 1)
        semester = "2s"

    start = max(semester_start, configured_start)

    if start > effective_today:
        raise ValueError(
            "Semestre fora do intervalo configurado. Consulta bloqueada."
        )

    yesterday = effective_today - timedelta(days=1)

    return {
        "start_date": start.strftime("%d/%m/%Y"),
        "end_date": effective_today.strftime("%d/%m/%Y"),
        "yesterday_date": yesterday.strftime("%d/%m/%Y"),
        "semester": semester,
        "current_year": str(year),
    }


def generate_date_windows(
    start_date: str,
    end_date: str,
    window_days: int,
) -> list[tuple[str, str]]:
    import pandas as pd

    start_ts = pd.to_datetime(start_date, dayfirst=True)
    end_ts = pd.to_datetime(end_date, dayfirst=True)
    windows: list[tuple[str, str]] = []

    current = start_ts
    while current <= end_ts:
        window_end = min(
            current + pd.Timedelta(days=window_days - 1),
            end_ts,
        )
        windows.append(
            (
                current.strftime("%d/%m/%Y"),
                window_end.strftime("%d/%m/%Y"),
            )
        )
        current = window_end + pd.Timedelta(days=1)

    return windows


if __name__ == "__main__":
    period = get_current_semester_period()

    print(f"Periodo: {period['start_date']} ate {period['end_date']}")
    print(f"Semestre: {period['semester']}")
    print(f"Ano: {period['current_year']}")
    print(f"Ontem: {period['yesterday_date']}")
