"""Catálogo local. Os três IDs originais continuam válidos nos backups."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Sound:
    name: str
    caption: str
    icon: str
    volume: int = 35


SOUNDS = {
    'rain': Sound('Chuva suave', 'Gotas leves na janela', 'CLOUD_QUEUE', 45),
    'heavy': Sound('Chuva intensa', 'Uma cortina de chuva', 'WATER_DROP_OUTLINED'),
    'forest': Sound('Floresta', 'Vento entre as folhas', 'FOREST_OUTLINED'),
    'sea': Sound('Ondas do mar', 'O vai e vem da maré', 'WAVES'),
    'fire': Sound('Lareira', 'Madeira crepitando', 'FIREPLACE_OUTLINED'),
    'night': Sound('Noite tranquila', 'Brisa e grilos ao longe', 'NIGHTS_STAY_OUTLINED', 25),
    'white': Sound('Ruído branco', 'Som uniforme e claro', 'BLUR_ON', 25),
    'brown': Sound('Ruído marrom', 'Um fundo mais grave', 'GRAPHIC_EQ', 30),
    'luna': Sound('Companhia da Luna', 'Latidos suaves de vez em quando', 'PETS', 8),
}
LEGACY_TRACKS = frozenset(('rain', 'night', 'luna'))
