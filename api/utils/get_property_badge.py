def get_property_badge(obj):
    model_name = obj.__class__.__name__

    if model_name == "DailyRental":
        return "Stan na dan"

    if obj.listing_type == "iznajmljivanje":
        return "Iznajmljivanje"

    if obj.listing_type == "prodaja":
        return "Prodaja"

    return None