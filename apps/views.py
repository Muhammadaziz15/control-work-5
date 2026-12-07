from rest_framework import filters, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema

from .models import Author, Book
from .serializers import AuthorSerializer, BookPageSerializer, BookSerializer


class AuthorViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Author.objects.all().order_by('name', 'id')
    serializer_class = AuthorSerializer

    @swagger_auto_schema(responses={200: BookPageSerializer})
    @action(detail=True, methods=['get'])
    def books(self, request, pk=None):
        author = self.get_object()
        books = Book.objects.filter(author=author).order_by('title', 'id')
        page = self.paginate_queryset(books)
        if page is not None:
            serializer = BookSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)
        serializer = BookSerializer(books, many=True, context={'request': request})
        return Response(serializer.data)


class BookViewSet(viewsets.ModelViewSet):
    queryset = Book.objects.select_related('author').all()
    serializer_class = BookSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [filters.SearchFilter]
    search_fields = ['title']

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                'author',
                openapi.IN_QUERY,
                description='Фильтр по id автора.',
                type=openapi.TYPE_INTEGER,
            ),
        ],
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def get_queryset(self):
        queryset = super().get_queryset()
        author_id = self.request.query_params.get('author')
        if author_id is not None:
            if not author_id.isdigit():
                raise ValidationError({'author': 'Укажите числовой id автора.'})
            queryset = queryset.filter(author_id=author_id)
        return queryset
