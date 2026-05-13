import unittest
from app import create_app
from app.extensions import db
from config import TestingConfig
from utils.auth import encode_token


class TestCustomers(unittest.TestCase):

    # ── SETUP & TEARDOWN ──────────────────────────────────────────────────
    def setUp(self):
        # Create a fresh app using TestingConfig (SQLite in memory, no rate limit)
        self.app = create_app(TestingConfig)
        self.client = self.app.test_client()

        with self.app.app_context():
            db.create_all()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    # ── HELPER METHODS ────────────────────────────────────────────────────
    def create_customer(self, email="john@test.com"):
        return self.client.post('/customers/', json={
            "name": "John Doe",
            "email": email,
            "phone": "555-1234",
            "password": "secret123"
        })

    def login_customer(self, email="john@test.com", password="secret123"):
        response = self.client.post('/customers/login', json={
            "email": email,
            "password": password
        })
        return response.get_json().get('token')

    def get_auth_header(self, token):
        return {"Authorization": f"Bearer {token}"}

    # ── POSITIVE TESTS ────────────────────────────────────────────────────
    def test_create_customer_success(self):
        response = self.create_customer()
        self.assertEqual(response.status_code, 201)
        data = response.get_json()
        self.assertEqual(data['name'], 'John Doe')
        self.assertEqual(data['email'], 'john@test.com')

    def test_get_all_customers(self):
        self.create_customer()
        response = self.client.get('/customers/')
        self.assertEqual(response.status_code, 200)

    def test_login_success(self):
        self.create_customer()
        response = self.client.post('/customers/login', json={
            "email": "john@test.com",
            "password": "secret123"
        })
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn('token', data)

    def test_get_my_tickets_with_token(self):
        self.create_customer()
        token = self.login_customer()
        response = self.client.get(
            '/customers/my-tickets',
            headers=self.get_auth_header(token)
        )
        self.assertEqual(response.status_code, 200)

    def test_update_customer_success(self):
        self.create_customer()
        token = self.login_customer()
        response = self.client.put(
            '/customers/1',
            json={
                "name": "John Updated",
                "email": "john@test.com",
                "phone": "555-9999",
                "password": "secret123"
            },
            headers=self.get_auth_header(token)
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['name'], 'John Updated')

    def test_delete_customer_success(self):
        self.create_customer()
        token = self.login_customer()
        response = self.client.delete(
            '/customers/1',
            headers=self.get_auth_header(token)
        )
        self.assertEqual(response.status_code, 200)

    # ── NEGATIVE TESTS ────────────────────────────────────────────────────
    def test_create_customer_missing_fields(self):
        # Missing email and password — should fail validation
        response = self.client.post('/customers/', json={
            "name": "Incomplete User"
        })
        self.assertEqual(response.status_code, 400)

    def test_create_duplicate_email(self):
        # Same email twice — should fail with 400
        self.create_customer()
        response = self.create_customer()
        self.assertEqual(response.status_code, 400)

    def test_login_wrong_password(self):
        self.create_customer()
        response = self.client.post('/customers/login', json={
            "email": "john@test.com",
            "password": "wrongpassword"
        })
        self.assertEqual(response.status_code, 401)

    def test_login_nonexistent_email(self):
        response = self.client.post('/customers/login', json={
            "email": "nobody@test.com",
            "password": "secret123"
        })
        self.assertEqual(response.status_code, 401)

    def test_get_my_tickets_no_token(self):
        # No Authorization header — should return 401
        response = self.client.get('/customers/my-tickets')
        self.assertEqual(response.status_code, 401)

    def test_update_customer_no_token(self):
        self.create_customer()
        response = self.client.put('/customers/1', json={
            "name": "Hacker",
            "email": "john@test.com",
            "phone": "000",
            "password": "abc"
        })
        self.assertEqual(response.status_code, 401)

    def test_update_other_customers_record(self):
        # Customer 1 tries to update Customer 2 — should get 403
        self.create_customer(email="customer1@test.com")
        self.create_customer(email="customer2@test.com")
        token = self.login_customer(email="customer1@test.com")
        response = self.client.put(
            '/customers/2',
            json={
                "name": "Sneaky",
                "email": "customer2@test.com",
                "phone": "000",
                "password": "abc"
            },
            headers=self.get_auth_header(token)
        )
        self.assertEqual(response.status_code, 403)

    def test_delete_nonexistent_customer(self):
        self.create_customer()
        token = self.login_customer()
        response = self.client.delete(
            '/customers/99999',
            headers=self.get_auth_header(token)
        )
        # 403 because token is for customer 1, not 99999
        self.assertEqual(response.status_code, 403)


if __name__ == '__main__':
    unittest.main()
