from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from .models import Author, Book


class BookApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.author = Author.objects.create(name='Jane Doe')
        self.other_author = Author.objects.create(name='John Smith')
        self.book = Book.objects.create(
            title='Django for Beginners',
            author=self.author,
            publication_year=2022,
        )
        Book.objects.create(
            title='Python Basics',
            author=self.other_author,
            publication_year=2021,
        )

    def test_books_can_be_read_without_authentication(self):
        response = self.client.get(reverse('book-list'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 2)

        detail_response = self.client.get(
            reverse('book-detail', args=[self.book.pk])
        )
        self.assertEqual(detail_response.status_code, 200)
        self.assertEqual(detail_response.data['title'], self.book.title)

    def test_anonymous_user_cannot_create_or_update_book(self):
        data = {
            'title': 'New Book',
            'author': self.author.pk,
            'publication_year': 2024,
        }

        create_response = self.client.post(reverse('book-list'), data)
        update_response = self.client.patch(
            reverse('book-detail', args=[self.book.pk]),
            {'title': 'Changed title'},
        )

        self.assertEqual(create_response.status_code, 401)
        self.assertEqual(update_response.status_code, 401)

    def test_authenticated_user_can_create_update_and_delete_book(self):
        user = get_user_model().objects.create_user(
            username='reader',
            password='test-password',
        )
        self.client.force_authenticate(user=user)
        url = reverse('book-list')

        create_response = self.client.post(
            url,
            {
                'title': 'New Book',
                'author': self.author.pk,
                'publication_year': 2024,
            },
        )
        self.assertEqual(create_response.status_code, 201)
        book_url = reverse('book-detail', args=[create_response.data['id']])

        update_response = self.client.patch(book_url, {'title': 'Updated Book'})
        self.assertEqual(update_response.status_code, 200)
        self.assertEqual(update_response.data['title'], 'Updated Book')

        delete_response = self.client.delete(book_url)
        self.assertEqual(delete_response.status_code, 204)

    def test_search_author_filter_and_pagination(self):
        Book.objects.create(
            title='Django REST Framework',
            author=self.author,
            publication_year=2023,
        )

        response = self.client.get(
            reverse('book-list'),
            {'author': self.author.pk, 'search': 'django', 'page_size': 1},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 2)
        self.assertEqual(len(response.data['results']), 1)
        self.assertIsNotNone(response.data['next'])

        author_books_response = self.client.get(
            reverse('author-books', args=[self.author.pk])
        )
        self.assertEqual(author_books_response.status_code, 200)
        self.assertEqual(author_books_response.data['count'], 2)

    def test_invalid_author_filter_returns_bad_request(self):
        response = self.client.get(reverse('book-list'), {'author': 'abc'})

        self.assertEqual(response.status_code, 400)

    def test_blank_book_title_is_rejected(self):
        user = get_user_model().objects.create_user(
            username='writer',
            password='test-password',
        )
        self.client.force_authenticate(user=user)

        response = self.client.post(
            reverse('book-list'),
            {
                'title': '   ',
                'author': self.author.pk,
                'publication_year': 2024,
            },
        )

        self.assertEqual(response.status_code, 400)

    def test_swagger_ui_and_openapi_schema_are_available(self):
        swagger_response = self.client.get(reverse('schema-swagger-ui'))
        schema_response = self.client.get('/swagger.json')

        self.assertEqual(swagger_response.status_code, 200)
        self.assertEqual(schema_response.status_code, 200)
        self.assertEqual(schema_response.data['basePath'], '/api')
        self.assertIn('/books/', schema_response.data['paths'])
        book_parameters = schema_response.data['paths']['/books/']['get']['parameters']
        self.assertIn('author', [parameter['name'] for parameter in book_parameters])
        author_books_response = schema_response.data['paths']['/authors/{id}/books/']['get']
        self.assertIn('BookPage', str(author_books_response['responses']['200']))
