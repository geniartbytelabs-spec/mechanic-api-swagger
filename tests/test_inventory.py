import unittest
from app import create_app
from app.extensions import db
from config import TestingConfig


class TestInventory(unittest.TestCase):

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
    def create_part(self, name="Oil Filter", price=12.99):
        return self.client.post('/inventory/', json={
            "name": name,
            "price": price
        })

    # ── POSITIVE TESTS ────────────────────────────────────────────────────
    def test_create_part_success(self):
        response = self.create_part()
        self.assertEqual(response.status_code, 201)
        data = response.get_json()
        self.assertEqual(data['name'], 'Oil Filter')
        self.assertAlmostEqual(data['price'], 12.99, places=2)

    def test_get_all_inventory(self):
        self.create_part()
        response = self.client.get('/inventory/')
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 1)

    def test_update_part_success(self):
        self.create_part()
        response = self.client.put('/inventory/1', json={
            "name": "Premium Oil Filter",
            "price": 19.99
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['name'], 'Premium Oil Filter')

    def test_delete_part_success(self):
        self.create_part()
        response = self.client.delete('/inventory/1')
        self.assertEqual(response.status_code, 200)

    def test_get_inventory_empty(self):
        # No parts yet — should return empty list, not error
        response = self.client.get('/inventory/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), [])

    def test_create_multiple_parts(self):
        self.create_part(name="Oil Filter", price=12.99)
        self.create_part(name="Brake Pad", price=35.00)
        response = self.client.get('/inventory/')
        self.assertEqual(len(response.get_json()), 2)

    # ── NEGATIVE TESTS ────────────────────────────────────────────────────
    def test_create_part_missing_name(self):
        # name is required — should fail with 400
        response = self.client.post('/inventory/', json={
            "price": 12.99
        })
        self.assertEqual(response.status_code, 400)

    def test_create_part_missing_price(self):
        # price is required — should fail with 400
        response = self.client.post('/inventory/', json={
            "name": "Mystery Part"
        })
        self.assertEqual(response.status_code, 400)

    def test_update_nonexistent_part(self):
        response = self.client.put('/inventory/99999', json={
            "name": "Ghost Part",
            "price": 5.00
        })
        self.assertEqual(response.status_code, 404)

    def test_delete_nonexistent_part(self):
        response = self.client.delete('/inventory/99999')
        self.assertEqual(response.status_code, 404)


if __name__ == '__main__':
    unittest.main()
