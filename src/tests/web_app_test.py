import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class TestWarehouseWebApp(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.directory.name) / "warehouse.sqlite3"
        self.app = create_app(self.database_path)
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def tearDown(self):
        self.directory.cleanup()

    def storages(self):
        with sqlite3.connect(self.database_path) as connection:
            return connection.execute(
                "SELECT id, name, capacity, balance FROM storages ORDER BY id"
            ).fetchall()

    def create_storage(self, name="Tools", capacity="5"):
        return self.client.post(
            "/storages",
            data={"name": name, "capacity": capacity},
            follow_redirects=True,
        )

    def test_create_storage_and_list_in_creation_order(self):
        self.create_storage()
        self.create_storage("Supplies", "8")

        response = self.client.get("/")
        storages = self.storages()

        self.assertIn(b"Tools", response.data)
        self.assertIn(b"Supplies", response.data)
        self.assertEqual([storage[1:] for storage in storages], [
            ("Tools", 5, 0),
            ("Supplies", 8, 0),
        ])
        self.assertNotEqual(storages[0][0], storages[1][0])

    def test_invalid_storage_is_not_created(self):
        response = self.create_storage("   ", "5")
        self.assertIn(b"Enter a name", response.data)
        response = self.create_storage("x" * 51, "5")
        self.assertIn(b"50 characters or fewer", response.data)
        response = self.create_storage("Bad capacity", "not a number")
        self.assertIn(b"positive integer", response.data)
        response = self.create_storage("Zero capacity", "0")
        self.assertIn(b"positive integer", response.data)
        self.assertEqual(self.storages(), [])

    def test_storage_name_at_limit_is_accepted(self):
        response = self.create_storage("x" * 50, "5")
        self.assertIn(b"Storage created", response.data)
        self.assertEqual(self.storages()[0][1], "x" * 50)

    def test_add_and_take_items_enforce_quantity_capacity_and_balance(self):
        self.create_storage()
        storage_id = self.storages()[0][0]

        response = self.client.post(
            f"/storages/{storage_id}/add", data={"quantity": "3"},
            follow_redirects=True,
        )
        self.assertIn(b"Items added", response.data)
        self.assertEqual(self.storages()[0][3], 3)

        response = self.client.post(
            f"/storages/{storage_id}/add", data={"quantity": "3"},
            follow_redirects=True,
        )
        self.assertIn(b"not enough capacity", response.data)
        self.assertEqual(self.storages()[0][3], 3)

        response = self.client.post(
            f"/storages/{storage_id}/take", data={"quantity": "2"},
            follow_redirects=True,
        )
        self.assertIn(b"Items taken", response.data)
        self.assertEqual(self.storages()[0][3], 1)

        response = self.client.post(
            f"/storages/{storage_id}/take", data={"quantity": "2"},
            follow_redirects=True,
        )
        self.assertIn(b"not enough items", response.data)
        self.assertEqual(self.storages()[0][3], 1)

    def test_invalid_item_quantities_do_not_change_balance(self):
        self.create_storage()
        storage_id = self.storages()[0][0]

        for quantity in ("0", "-1", "invalid"):
            response = self.client.post(
                f"/storages/{storage_id}/add",
                data={"quantity": quantity},
                follow_redirects=True,
            )
            self.assertIn(b"positive integer", response.data)

        self.assertEqual(self.storages()[0][3], 0)

    def test_storage_data_persists_between_app_instances(self):
        self.create_storage()
        app = create_app(self.database_path)
        response = app.test_client().get("/")
        self.assertIn(b"Tools", response.data)


if __name__ == "__main__":
    unittest.main()
