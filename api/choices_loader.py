import inspect
from api import choices

def get_all_choices():
    choices_map = {}

    for name, value in inspect.getmembers(choices):

        if (
            isinstance(value, list)
            and all(isinstance(i, tuple) and len(i) == 2 for i in value)
        ):
            choices_map[name.lower()] = dict(value)

    # 🔥 DODAJ OVO
    choices_map["kategorija_map"] = choices.KATEGORIJA_MAP

    return choices_map