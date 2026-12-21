
from dataclasses import dataclass


@dataclass(frozen=True)
class Phase:

    kind: str
    number: int
    seconds: int


class PomodoroCycle:

    def __init__(
        self,
        focus_minutes=25,
        short_minutes=5,
        long_minutes=15,
        cycles=4,
    ):

        # Validar configurações

        for value, maximum in [
            (focus_minutes, 90),
            (short_minutes, 30),
            (long_minutes, 60),
            (cycles, 8),
        ]:

            if (
                not isinstance(value, int)
                or not 1 <= value <= maximum
            ):

                raise ValueError(
                    "Configuração inválida."
                )

        self.phases = []
        self.index = 0
        self.all_completed = True
        self.cycles = cycles

        # Organizar etapas de foco e descanso

        for number in range(1, cycles + 1):

            self.phases.append(
                Phase(
                    "focus",
                    number,
                    focus_minutes * 60,
                )
            )

            is_last = number == cycles

            self.phases.append(
                Phase(
                    "long" if is_last else "short",
                    number,
                    (
                        long_minutes
                        if is_last
                        else short_minutes
                    ) * 60,
                )
            )

    # Etapa atual

    @property
    def current(self):

        if self.index < len(self.phases):

            return self.phases[self.index]

        return None

    # Avançar para a próxima etapa

    def advance(self, *, completed=True):

        if self.current is not None:

            self.all_completed &= completed
            self.index += 1

        return self.current
