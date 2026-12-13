import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
import database
from artwork_ui import read_history

class StorageScopeTests(unittest.TestCase):
    def test_anonymous_cannot_read_tasks(self):
        with patch("database.get_user", return_value=None), patch("database.get_client") as client:
            with self.assertRaises(PermissionError):
                database.get_tasks()
            client.assert_not_called()

    def test_task_pages_use_current_owner(self):
        client = Mock()
        query = client.table.return_value
        query.select.return_value = query
        query.eq.return_value = query
        query.order.return_value = query
        query.range.return_value = query
        query.execute.side_effect = [SimpleNamespace(data=[{"user_id":"a"}]*500), SimpleNamespace(data=[{"user_id":"a"}])]
        with patch("database.get_user", return_value=SimpleNamespace(id="a")), patch("database.get_client", return_value=client):
            self.assertEqual(len(database.get_tasks()), 501)
        self.assertEqual(query.range.call_count, 2)
        self.assertEqual(query.eq.call_count, 2)
        query.eq.assert_called_with("user_id", "a")

    def test_reject_unscoped_task_responses(self):
        for row in ({"user_id":"b"}, {}):
            with self.subTest(row=row):
                client = Mock()
                query = client.table.return_value
                for method in ("select", "eq", "order", "range"):
                    getattr(query, method).return_value = query
                query.execute.return_value = SimpleNamespace(data=[row])
                with patch("database.get_user", return_value=SimpleNamespace(id="a")), patch("database.get_client", return_value=client):
                    with self.assertRaises(PermissionError):
                        database.get_tasks()

    def test_update_and_delete_query_include_owner(self):
        client = Mock()
        query = client.table.return_value
        for method in ("update", "delete", "eq"):
            getattr(query, method).return_value = query
        query.execute.return_value = SimpleNamespace(data=[{"user_id":"a"}])
        with patch("database.get_user", return_value=SimpleNamespace(id="a")), patch("database.get_client", return_value=client):
            database.update_task("task", "Fictional", "Assigned")
            query.eq.assert_any_call("id", "task")
            query.eq.assert_called_with("user_id", "a")
            query.eq.reset_mock()
            database.delete_task("task")
            query.eq.assert_any_call("id", "task")
            query.eq.assert_called_with("user_id", "a")

    def test_reject_foreign_artwork_response(self):
        for row in ({"user_id":"b","task_id":"task"}, {"user_id":"a","task_id":"other"}, {}):
            with self.subTest(row=row):
                client = Mock()
                query = client.table.return_value
                for method in ("select", "eq", "order", "range"):
                    getattr(query, method).return_value = query
                query.execute.return_value = SimpleNamespace(data=[row])
                with self.assertRaises(PermissionError):
                    read_history(client, "a", "task")
