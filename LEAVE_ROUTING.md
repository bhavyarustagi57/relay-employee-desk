# When 12 days is the wrong answer

Ask Relay “What is my annual leave balance?” and the demo account has 12 days left. Change one word to **bereavement**. The old router gave exactly the same answer, right down to the database citation.

That citation made this bug easy to miss. The number was valid for annual leave. The employee had asked a different question.

## Following the request

The [LangGraph guard](agent.py) classifies the question before any model sees it. A personal question containing both “leave” and “balance” reaches a branch that checks for unsupported leave types. Sick leave was on that list. Bereavement and sabbatical were checked later, in the policy path. By then the balance branch had already returned.

The [MCP tool](tools_server.py) takes no arguments. It can only read the demo employee’s annual balance from [one view](init.sql). That restriction limits what the tool can access, but also means it has no way to notice a mismatch between the question and its purpose.

## Testing the decision

The [regression test](test_leave_routes.py) runs the graph with a deliberately unhelpful stand-in for MCP. Whenever called, it returns 12. That makes a bad routing decision visible even with a healthy tool. The test also checks that an unsupported request never opens the transport. A polite refusal after a needless database lookup would fail that check.

| Input | Before | After |
| --- | --- | --- |
| My bereavement or sabbatical leave balance (two separate questions) | Annual balance, 12 days | Abstain before MCP |
| Sick, parental, maternity, paternity or unpaid balance | Abstain | Abstain |
| My annual leave balance | 12 days | 12 days, one tool call |
| Annual entitlement for employees | 20 days | 20 days from the handbook |
| Another employee’s annual balance | Denied | Denied |

The patch adds both missing terms to the early check. On Python 3.12, two of ten inputs failed against [the original router](https://github.com/bhavyarustagi57/relay-employee-desk/blob/7b2bf508ec34ce57e60da2a1b563bc86eadb63c7/agent.py). All ten passed after the change. These are four unittest methods, one with seven subtests. The run used local policy retrieval and mocked MCP, with no live database or model calls.

From the repository root, with the project dependencies installed, run

```sh
python -m unittest -v test_leave_routes
```

## The remaining risk

Try “What is my study leave balance?” The keyword list still misses that category. A better next experiment would allow only explicit annual leave and documented aliases, then ask for clarification on ambiguous requests. The cost is an extra turn for some people. To measure the trade-off, track both wrong tool calls on unsupported categories and unnecessary clarifications on ordinary annual leave requests.

Written and tested with AI assistance.
