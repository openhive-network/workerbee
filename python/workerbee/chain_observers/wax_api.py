"""Wax API extension for WorkerBee — adds block_api to the chain.

Mirrors src/wax/index.ts (chain.extend<WaxExtendTypes>).
"""

from __future__ import annotations

from hiveio_api.block_api import BlockApi
from wax import declare_api
from wax.api.collection import WaxApiCollection


class WorkerBeeApiCollection(WaxApiCollection):
    # Subclassing WaxApiCollection gives us its apis (database_api, ...) as
    # statically-typed attributes, so a chain typed as
    # ``IHiveChainInterface[WorkerBeeApiCollection]`` exposes both block_api and
    # the standard apis without any casts at the call sites. wax creates the
    # instance of each declared api (``declare_api`` types it as the instance).
    block_api = declare_api(BlockApi)
