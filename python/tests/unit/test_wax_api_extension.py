"""Regression tests for the WorkerBee wax api extension (block_api binding).

``WorkerBeeApiCollection`` declares ``block_api`` by wax's ``declare_api`` -
wax's ``api_collection_factory`` creates its instance, next to the standard apis
of ``WaxApiCollection``. Without the instance ``block_api`` would stay the bare
``BlockApi`` class - making ``block_api.get_block()`` fail with
``missing 1 required positional argument: 'this'``.

These tests drive the real wax factory through the public chain API (offline —
constructing the chain and reading ``.api`` does not open a connection).
"""

from __future__ import annotations

from hiveio_api.block_api import BlockApi
from hiveio_api.database_api import DatabaseApi
from wax import WaxChainOptions, create_hive_chain

from workerbee.chain_observers.wax_api import WorkerBeeApiCollection


def test_extends_binds_block_api_to_instance() -> None:
    chain = create_hive_chain(WaxChainOptions(endpoint_url="http://localhost:8090"))
    api = chain.extends(WorkerBeeApiCollection).api

    # block_api must be a bound instance, NOT the bare class.
    assert isinstance(api.block_api, BlockApi)
    assert api.block_api is not BlockApi
    assert api.block_api.get_block.__self__ is api.block_api

    # The standard apis from the base collection must still be bound.
    assert isinstance(api.database_api, DatabaseApi)
