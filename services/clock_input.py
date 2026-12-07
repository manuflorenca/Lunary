"""Formatação local do campo de horário, sem dependências externas."""
def format_clock_input(value):
    value = str(value or '')
    if ':' in value:
        left, _, right = value.partition(':')
        if len(left) == 1 and left.isascii() and left.isdigit() and len(right) == 2 and right.isascii() and right.isdigit():
            return left.zfill(2) + ':' + right
    digits = ''.join(c for c in value if c in '0123456789')[:4]
    return digits[:2] + ':' + digits[2:] if len(digits) > 2 else digits


async def format_clock_field(e):
    control = e.control
    formatted = format_clock_input(control.value)
    if control.value != formatted:
        control.value = formatted
        control.update()
