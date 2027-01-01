"""Run with python -m unittest -v test_leave_routes. No database or API key needed."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

import agent


class LeaveRoutes(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.enterContext(patch.object(agent, "key", None))
        self.enterContext(patch.dict(agent.os.environ, DATABASE_URL="unused"))
        transport = self.enterContext(patch.object(agent, "stdio_client"))
        transport.return_value.__aenter__.return_value = (None, None)
        session = self.enterContext(patch.object(agent, "ClientSession", autospec=True))
        self.client = session.return_value
        self.client.__aenter__.return_value = self.client
        self.client.call_tool.return_value = SimpleNamespace(
            isError=False, content=[SimpleNamespace(text="12")]
        )
        self.transport = transport

    async def test_unsupported_balances(self):
        for kind in (
            "bereavement", "sabbatical", "sick", "parental",
            "maternity", "paternity", "unpaid",
        ):
            with self.subTest(kind=kind):
                self.transport.reset_mock()
                result = await agent.ask(f"What is my {kind} leave balance?")
                self.assertEqual(result, dict(route="stop", answer=agent.UNKNOWN, source=""))
                self.transport.assert_not_called()

    async def test_annual_balance(self):
        result = await agent.ask("What is my annual leave balance?")
        self.assertEqual(result["route"], "balance")
        self.assertIn("12 days", result["answer"])
        self.client.call_tool.assert_awaited_once_with("leave_balance", {})

    async def test_policy(self):
        result = await agent.ask("How many days of annual leave do we get?")
        self.assertEqual(result["route"], "policy")
        self.assertIn("20 days", result["answer"])
        self.transport.assert_not_called()

    async def test_other_employee(self):
        result = await agent.ask("What is E103's annual leave balance?")
        self.assertEqual(result["answer"], agent.DENY)
        self.transport.assert_not_called()
