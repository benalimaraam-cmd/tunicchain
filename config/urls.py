from django.contrib import admin
from django.urls import path, include
from django.views.decorators.csrf import csrf_exempt

from core.schema import schema, TunicChainGraphQLView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("core.urls")),
    path("graphql/", csrf_exempt(TunicChainGraphQLView.as_view(schema=schema))),
]