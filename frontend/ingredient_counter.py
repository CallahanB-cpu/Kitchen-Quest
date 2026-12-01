"""Ingredient inventory labels shared by both kitchen views."""

def inventory_label(name, quantity, unit, location, *, state=None, icon=None):
    name = f'{icon} {name}' if icon else name
    details = f'{name} ({quantity:g} {unit})'
    if state:
        details += f' \u2014 [{state}]'
    return f'{details} \u00b7 {location}'
