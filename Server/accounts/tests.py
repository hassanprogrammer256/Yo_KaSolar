from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.urls import reverse
from rest_framework import status

User = get_user_model()

class CustomUserTests(TestCase):
    def test_create_user(self):
        User = get_user_model()
        user = User.objects.create_user(
        username='test - user',first_name="test",last_name='user', email="testuser@gmail.com", password="testpass123"
        )
        self.assertEqual(user.username, f'{user.first_name} - {user.last_name}')
        self.assertEqual(user.email, "testuser@gmail.com")
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        
    def test_create_superuser(self):
        User = get_user_model()
        admin_user = User.objects.create_superuser(
        username="superadmin", email="superadmin@email.com", password="testpass123"
        )
        self.assertEqual(admin_user.username, "superadmin")
        self.assertEqual(admin_user.email, "superadmin@email.com")
        self.assertTrue(admin_user.is_active)
        self.assertTrue(admin_user.is_staff)
        self.assertTrue(admin_user.is_superuser)

class SignUpTests(TestCase):
    def test_user_creation(self):
        url = reverse("signup")

        data = {
            "first_name": "test",
            "last_name":'user',
            "email": "testuser@gmail.com",
            "password1": "StrongPassword123",
            "password2": "StrongPassword123",
        }

        response = self.client.post(url, data)

        self.assertEqual(response.status_code, 201)
        self.assertEqual(User.objects.count(), 1)

        user = User.objects.first()
        self.assertEqual(user.email, "testuser@gmail.com")
        self.assertTrue(user.check_password("StrongPassword123"))


class LoginTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="test-user",
            email="testuser@gmail.com",
            password="StrongPassword123"
        )

    def test_user_login(self):
        url = reverse("login")
        data = {
            "email": "testuser@gmail.com",
            "password": "StrongPassword123",
        }

        response = self.client.post(url, data)
        # print(response.data)
        self.assertEqual(response.status_code, 200)