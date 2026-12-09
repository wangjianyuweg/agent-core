"""Check public stream subscriptions with two ordinary in-memory fixture events."""
import asyncio
import json
import sys
from unittest.mock import patch

from openjiuwen.core.session.agent import Session
from openjiuwen.core.session.stream.base import BaseStreamMode, OutputSchema, TraceSchema
from openjiuwen.core.session.stream.emitter import StreamEmitter
from openjiuwen.core.session.stream.manager import StreamWriterManager
from openjiuwen.core.single_agent.agents.react_agent import ReActAgent
from openjiuwen.core.single_agent.schema.agent_card import AgentCard
from openjiuwen.harness.deep_agent import DeepAgent
from openjiuwen.harness.schema.config import DeepAgentConfig


async def collect(path, requested):
    card = AgentCard(name='display_subscription_test')
    manager = StreamWriterManager(StreamEmitter())
    session = Session(session_id='sample-'+path, card=card, stream_writer_manager=manager)
    react = ReActAgent(card)
    deep = DeepAgent(card)
    deep.set_react_agent(react, initialized=True)
    deep._deep_config = DeepAgentConfig(enable_task_loop=path == 'task-loop')

    async def fixture_events():
        await manager.get_writer(BaseStreamMode.OUTPUT).write({'type': 'fixture', 'index': 0, 'payload': 'A'})
        await manager.get_writer(BaseStreamMode.TRACE).write({'type': 'fixture', 'payload': 'B'})

    async def synthetic_invoke(*args, **kwargs):
        await fixture_events()
        return []

    async def synthetic_rounds(*args, **kwargs):
        await fixture_events()
        for result in []:
            yield result

    agent = react if path == 'react' else deep
    with patch.object(react, 'invoke', synthetic_invoke), patch.object(deep, '_run_task_loop', synthetic_rounds):
        observed = []
        async for frame in agent.stream({'query': 'sample'}, session, requested):
            observed.append({OutputSchema: 'output', TraceSchema: 'trace'}[type(frame)])
    return observed


async def main(label):
    for path in ('react', 'single-round', 'task-loop'):
        for modes in (None, [BaseStreamMode.OUTPUT], [BaseStreamMode.TRACE]):
            expected = [mode.value for mode in modes] if modes is not None else ['output', 'trace']
            observed = await asyncio.wait_for(collect(path, modes), timeout=12)
            print(json.dumps({'version': label, 'path': path,
                              'requested': None if modes is None else expected,
                              'expected': expected, 'observed': observed,
                              'result': 'PASS' if observed == expected else 'FAIL'}), flush=True)


if __name__ == '__main__':
    asyncio.run(main(sys.argv[1]))
