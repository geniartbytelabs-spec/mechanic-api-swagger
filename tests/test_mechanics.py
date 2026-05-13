import unittest
from app import create_app
from app.extensions import db
from config import TestingConfig


class TestMechanics(unittest.TestCase):

    def setUp(self):
        self.app = create_app(TestingConfig)
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    # ── HELPERS ───────────────────────────────────────────────────────────
    def create_mechanic(self, email="jane@shop.com"):
        return self.client.post('/mechanics/', json={
            "name": "Jane Smith",
            "email": email,
            "phone": "555-5678",
            "salary": 55000,
            "password": "mechanic123"
        })

    def login_mechanic(self, email="jane@shop.com", password="mechanic123"):
        response = self.client.post('/mechanics/login', json={
            "email": email,
            "password": password
        })
        return response.get_json().get('token')

    def get_auth_header(self, token):
        return {"Authorization": f"Bearer {token}"}

    # ── POSITIVE TESTS ────────────────────────────────────────────────────
    def test_create_mechanic_success(self):
        response = self.create_mechanic()
        self.assertEqual(response.status_code, 201)
        data = response.get_json()
        self.assertEqual(data['name'], 'Jane Smith')
        self.assertEqual(data['email'], 'jane@shop.com')

    def test_get_all_mechanics(self):
        self.create_mechanic()
        response = self.client.get('/mechanics/')
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 1)

    def test_mechanic_login_success(self):
        self.create_mechanic()
        response = self.client.post('/mechanics/login', json={
            "email": "jane@shop.com",
            "password": "mechanic123"
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('token', response.get_json())

    def test_get_most_worked(self):
        self.create_mechanic()
        response = self.client.get('/mechanics/most-worked')
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIsInstance(data, list)
        # Each item must include ticket_count field
        self.assertIn('ticket_count', data[0])

    def test_update_mechanic_success(self):
        self.create_mechanic()
        token = self.login_mechanic()
        response = self.client.put(
            '/mechanics/1',
            json={
                "name": "Jane Updated",
                "email": "jane@shop.com",
                "phone": "555-0000",
                "salary": 65000,
                "password": "mechanic123"
            },
            headers=self.get_auth_header(token)
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['name'], 'Jane Updated')

    def test_delete_mechanic_success(self):
        self.create_mechanic()
        token = self.login_mechanic()
        response = self.client.delete(
            '/mechanics/1',
            headers=self.get_auth_header(token)
        )
        self.assertEqual(response.status_code, 200)

    # ── NEGATIVE TESTS ────────────────────────────────────────────────────
    def test_create_mechanic_missing_salary(self):
        # salary is required — should fail with 400
        response = self.client.post('/mechanics/', json={
            "name": "No Salary",
            "email": "nosalary@shop.com",
            "phone": "555-0000",
            "password": "mechanic123"
        })
        self.assertEqual(response.status_code, 400)

    def test_create_duplicate_email(self):
        self.create_mechanic()
        response = self.create_mechanic()
        self.assertEqual(response.status_code, 400)

    def test_login_wrong_password(self):
        self.create_mechanic()
        response = self.client.post('/mechanics/login', json={
            "email": "jane@shop.com",
            "password": "wrongpassword"
        })
        self.assertEqual(response.status_code, 401)

    def test_update_mechanic_no_token(self):
        # No token — should return 401
        self.create_mechanic()
        response = self.client.put('/mechanics/1', json={
            "name": "Hacker",
            "email": "jane@shop.com",
            "phone": "000",
            "salary": 1,
            "password": "abc"
        })
        self.assertEqual(response.status_code, 401)

    def test_update_nonexistent_mechanic(self):
        self.create_mechanic()
        token = self.login_mechanic()
        response = self.client.put(
            '/mechanics/99999',
            json={
                "name": "Ghost",
                "email": "ghost@shop.com",
                "phone": "000",
                "salary": 1,
                "password": "abc"
            },
            headers=self.get_auth_header(token)
        )
        self.assertEqual(response.status_code, 404)

    def test_delete_nonexistent_mechanic(self):
        self.create_mechanic()
        token = self.login_mechanic()
        response = self.client.delete(
            '/mechanics/99999',
            headers=self.get_auth_header(token)
        )
        self.assertEqual(response.status_code, 404)


if __name__ == '__main__':
    unittest.main()
