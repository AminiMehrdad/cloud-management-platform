from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView


class LiveHealthView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        auth=[],
        responses={
            200: inline_serializer(
                name="LiveHealthResponse",
                fields={"status": serializers.CharField()},
            )
        },
    )
    def get(self, request: Request) -> Response:
        return Response({"status": "ok"})
