
from rest_framework.generics import ListAPIView

from ..models import QuickLink
from ..serializers import QuickLinkSerializer


class QuickLinkListView(ListAPIView):
    serializer_class = QuickLinkSerializer

    def get_queryset(self):
        queryset = QuickLink.objects.filter(
            is_active=True
        ).order_by("order", "id")

        listing_type = self.request.query_params.get("listing_type")

        if listing_type:
            queryset = queryset.filter(
                listing_types__contains=[listing_type]
            )

        return queryset
