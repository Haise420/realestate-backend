def get_choice_labels(instance, field_name):
    field = instance._meta.get_field(field_name)

    choices = dict(field.choices)

    values = getattr(instance, field_name, None)

    if not values:
        return []

    if isinstance(values, str):
        values = values.split(",")

    return [
        choices.get(value, value)
        for value in values
    ]