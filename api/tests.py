from django.test import TestCase
from rest_framework.test import APITestCase
from django.urls import reverse


class AuthTests(APITestCase):

    def test_register_login_me_flow(self):
        # REGISTER
        register_url = "/api/auth/register/"
        register_data = {
            "email": "test@test.com",
            "password": "StrongPass123!",
            "first_name": "Test",
            "last_name": "User",
            "cell_phone": "123456",
            "address": "Test address",
            "city": "novi_sad",
            "postal_code": "21000",
            "client_type": "fizicko_lice"
        }
        
        response = self.client.post(register_url, register_data, format="json")
        print(response.data)
        self.assertEqual(response.status_code, 201)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

        # LOGIN
        login_url = "/api/auth/login/"
        login_data = {
            "email": "test@test.com",
            "password": "StrongPass123!"
        }

        response = self.client.post(login_url, login_data, format="json")
        print(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)

        access_token = response.data["access"]

        # ME (authenticated)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")
        response = self.client.get("/api/auth/me/")
        print(response.data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["email"], "test@test.com")

    def test_me_requires_auth(self):
        response = self.client.get("/api/auth/me/")
        self.assertEqual(response.status_code, 401)
        
class CategoryTests(APITestCase):
    def test_categories(self):
        response = self.client.get("/api/categories/")
        self.assertEqual(response.status_code, 200)