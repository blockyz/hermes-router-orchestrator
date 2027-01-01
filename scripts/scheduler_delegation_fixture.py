"""Test-only SDK DelegationProvider: real Scheduler, static native fallback.

Synthetic suitability only. Planning a native chain is NOT fresh fallback
admission, per-wire admission, settlement, or production integration.
"""
import copy
import json
import os
import sqlite3
import sys
import uuid
from dataclasses import asdict
from pathlib import Path

from hermes_sdk import Plugin
from hermes_sdk.providers import DelegationProvider

plugin = Plugin()


class SchedulerFixture(DelegationProvider):
    name = 'scheduler_fixture'

    @property
    def summary(self):
        return 'Contained synthetic Scheduler chain experiment only'

    def route_task(self, task, config):
        # Explicit trusted harness path, never a model-facing parameter.
        root = Path(os.environ['SCHEDULER_FIXTURE_ROOT'])
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))
        from desktop_router.native_inventory import prepare
        from router.scheduler import TaskContract

        output = Path(os.environ['HERMES_HOME']).parent
        db_path = output / 'scheduler.db'
        scheduler, bindings = prepare(output / 'catalog.json', db_path)
        contract = TaskContract(capability='ROUTINE_CODING', task_class='coding',
                                objective=task['goal'], task_id='controlled-task',
                                allowed_execution_adapters=['AGENTIC'])
        run = uuid.uuid4().hex
        planned, decisions, excluded = [], [], set()
        while True:
            candidate_scheduler = copy.copy(scheduler)
            candidate_scheduler.inventory_order = tuple(
                m for m in scheduler.inventory_order if m not in excluded) or ('__closed__',)
            decision = candidate_scheduler.schedule(contract, run, contract.task_id)
            decisions.append(asdict(decision))
            if not decision.selected_model:
                break
            model = decision.selected_model
            if model in excluded:
                raise RuntimeError('Scheduler returned excluded candidate')
            planned.append(bindings[model])
            excluded.add(model)
        if not planned:
            raise ValueError('No compatible synthetic Scheduler candidate')
        settings = self.settings(config)
        routes = [{'provider': b['provider'], 'model': b['model'],
                   'base_url': settings['base_url'], 'api_key': 'synthetic-not-a-secret'}
                  for b in planned]
        record = {'route_task_call': run, 'task_id': contract.task_id,
                  'contract': asdict(contract), 'decisions': decisions,
                  'native_chain': [r['model'] for r in routes],
                  'fresh_fallback_admission': False,
                  'production_admission': 'NOT_IMPLEMENTED',
                  'source': 'synthetic test-only catalog, real existing Scheduler'}
        with sqlite3.connect(db_path) as db:
            db.execute('CREATE TABLE IF NOT EXISTS fixture_scheduler_decisions '
                       '(call_id TEXT PRIMARY KEY, task_id TEXT NOT NULL, evidence TEXT NOT NULL)')
            db.execute('INSERT INTO fixture_scheduler_decisions VALUES (?,?,?)',
                       (run, contract.task_id, json.dumps(record)))
        with (output / 'scheduler-decisions.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(record) + '\n')
        return dict(routes[0], fallback_providers=routes[1:], label='Scheduler synthetic chain')


plugin.provider(SchedulerFixture())
