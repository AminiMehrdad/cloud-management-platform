from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.utils.urls import remove_query_param, replace_query_param


class StandardPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 50

    def get_page_size(self, request):
        raw = request.query_params.get(self.page_size_query_param)
        if raw is None:
            return self.page_size
        try:
            page_size = int(raw)
        except (TypeError, ValueError) as exc:
            raise ValidationError({"page_size": ["Enter a valid page size."]}) from exc
        if page_size < 1 or page_size > self.max_page_size:
            raise ValidationError({"page_size": ["Page size must be between 1 and 50."]})
        return page_size

    def paginate_queryset(self, queryset, request, view=None):
        try:
            return super().paginate_queryset(queryset, request, view)
        except NotFound:
            raise NotFound()

    def paginate_list(self, items, request):
        page_size = self.get_page_size(request)
        raw_page = request.query_params.get(self.page_query_param, "1")
        try:
            page_number = int(raw_page)
        except (TypeError, ValueError) as exc:
            raise NotFound() from exc
        if page_number < 1:
            raise NotFound()

        count = len(items)
        if count == 0:
            if page_number != 1:
                raise NotFound()
            page_items = []
        else:
            last_page = (count + page_size - 1) // page_size
            if page_number > last_page:
                raise NotFound()
            start = (page_number - 1) * page_size
            page_items = items[start : start + page_size]

        def page_url(number: int) -> str:
            url = request.build_absolute_uri()
            if number == 1:
                return remove_query_param(url, self.page_query_param)
            return replace_query_param(url, self.page_query_param, number)

        next_link = page_url(page_number + 1) if page_number * page_size < count else None
        previous_link = None
        if page_number > 1:
            previous_link = page_url(page_number - 1)
        return Response(
            {
                "count": count,
                "next": next_link,
                "previous": previous_link,
                "results": page_items,
            }
        )
