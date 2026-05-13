import unittest
from app import create_app
from app.extensions import db
from config import TestingConfig


class TestServiceTickets(unittest.TestCase):

    def setUp(self):
        self.app = create_app(TestingConfig)
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()

        # Pre-create a customer (tickets require a customer_id)
        self.client.post('/customers/', json={
            "name": "Ticket Owner",
            "email": "owner@test.com",
            "phone": "555-7777",
            "password": "pass123"
        })

        # Pre-create a mechanic
        self.client.post('/mechanics/', json={
            "name": "Test Mechanic",
            "email": "mech@shop.com",
            "phone": "555-8888",
            "salary": 50000,
            "password": "mech123"
        })

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    # ── HELPERS ───────────────────────────────────────────────────────────
    def create_ticket(self, vin="1HGCM82633A123456", customer_id=1):
        return self.client.post('/service-tickets/', json={
            "vin": vin,
            "service_date": "2024-11-01",
            "service_desc": "Oil change",
            "customer_id": customer_id
        })

    # ── POSITIVE TESTS ────────────────────────────────────────────────────
    def test_create_ticket_success(self):
        response = self.create_ticket()
        self.assertEqual(response.status_code, 201)
        data = response.get_json()
        self.assertEqual(data['vin'], '1HGCM82633A123456')
        self.assertEqual(data['customer_id'], 1)

    def test_get_all_tickets(self):
        self.create_ticket()
        response = self.client.get('/service-tickets/')
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 1)

    def test_assign_mechanic_success(self):
        self.create_ticket()
        response = self.client.put('/service-tickets/1/assign-mechanic/1')
        self.assertEqual(response.status_code, 200)

    def test_remove_mechanic_success(self):
        self.create_ticket()
        # Assign first, then remove
        self.client.put('/service-tickets/1/assign-mechanic/1')
        response = self.client.put('/service-tickets/1/remove-mechanic/1')
        self.assertEqual(response.status_code, 200)

    def test_edit_ticket_mechanics_success(self):
        self.create_ticket()
        response = self.client.put('/service-tickets/1/edit', json={
            "add_ids": [1],
            "remove_ids": []
        })
        self.assertEqual(response.status_code, 200)

    def test_add_part_to_ticket(self):
        # Create a part first
        self.client.post('/inventory/', json={
            "name": "Oil Filter",
            "price": 12.99
        })
        self.create_ticket()
        response = self.client.post('/service-tickets/1/add-part', json={
            "inventory_id": 1
        })
        self.assertEqual(response.status_code, 200)

    # ── NEGATIVE TESTS ────────────────────────────────────────────────────
    def test_create_ticket_missing_vin(self):
        # VIN is required — should fail with 400
        response = self.client.post('/service-tickets/', json={
            "service_date": "2024-11-01",
            "service_desc": "Oil change",
            "customer_id": 1
        })
        self.assertEqual(response.status_code, 400)

    def test_assign_mechanic_ticket_not_found(self):
        response = self.client.put('/service-tickets/99999/assign-mechanic/1')
        self.assertEqual(response.status_code, 404)

    def test_assign_mechanic_mechanic_not_found(self):
        self.create_ticket()
        response = self.client.put('/service-tickets/1/assign-mechanic/99999')
        self.assertEqual(response.status_code, 404)

    def test_assign_same_mechanic_twice(self):
        self.create_ticket()
        self.client.put('/service-tickets/1/assign-mechanic/1')
        # Assign the same mechanic again — should return 400
        response = self.client.put('/service-tickets/1/assign-mechanic/1')
        self.assertEqual(response.status_code, 400)

    def test_remove_unassigned_mechanic(self):
        self.create_ticket()
        # Mechanic was never assigned — should return 400
        response = self.client.put('/service-tickets/1/remove-mechanic/1')
        self.assertEqual(response.status_code, 400)

    def test_edit_ticket_not_found(self):
        response = self.client.put('/service-tickets/99999/edit', json={
            "add_ids": [1],
            "remove_ids": []
        })
        self.assertEqual(response.status_code, 404)

    def test_add_part_ticket_not_found(self):
        response = self.client.post('/service-tickets/99999/add-part', json={
            "inventory_id": 1
        })
        self.assertEqual(response.status_code, 404)


if __name__ == '__main__':
    unittest.main()
