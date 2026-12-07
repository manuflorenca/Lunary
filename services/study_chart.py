"""Escala do gráfico em segundos, sem arredondar os dados de estudo."""
import math


def chart_step(values):
    maximum = max(values, default=0)
    if maximum <= 0:
        return 900
    steps = (1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 900, 1800,
             3600, 7200, 10800, 18000, 21600, 36000, 43200, 86400,
             172800, 180000, 360000, 720000, 1800000, 3600000)
    return next((step for step in steps if step * 4 >= maximum),
                math.ceil(maximum / 14400) * 3600)


def axis_label(seconds):
    if seconds == 0:
        return '0'
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f'{hours}h{minutes:02d}m' if minutes else f'{hours}h'
    if minutes:
        return f'{minutes}m{secs:02d}s' if secs else f'{minutes}m'
    return f'{secs}s'
