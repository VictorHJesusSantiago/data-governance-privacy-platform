"""Domain-specific operational controls for Energy Claims / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0921"
PACK_NAME = 'Energy Claims / Source register and connector provenance'
DOMAIN_CONTEXT = 'energy claims'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0921-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='energy claims: identify each registered source with an opaque key',
        recommendation='energy claims: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0921-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='energy claims: name each registered source for operational review',
        recommendation='energy claims: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0921-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='energy claims: keep source labels within the published catalog limit',
        recommendation='energy claims: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0921-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='energy claims: avoid duplicate source labels in the organization catalog',
        recommendation='energy claims: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0921-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='energy claims: assign an accountable owner to each source',
        recommendation='energy claims: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0921-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='energy claims: keep accountable source labels safely bounded',
        recommendation='energy claims: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0921-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='energy claims: use a registered local demonstration connector',
        recommendation='energy claims: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0921-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='energy claims: retain the explicit synthetic connector namespace',
        recommendation='energy claims: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0921-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='energy claims: keep connector identifiers within a bounded display size',
        recommendation='energy claims: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0921-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='energy claims: make simulated source status explicit and affirmative',
        recommendation='energy claims: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0921-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='energy claims: use a supported source lifecycle state',
        recommendation='energy claims: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0921-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='energy claims: preserve a parseable source registration timestamp',
        recommendation='energy claims: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0921-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='energy claims: preserve a parseable source update timestamp',
        recommendation='energy claims: Use the service timestamp for source updates.',
    ),
)

def evaluate(snapshot, organization_id, *, cache=None):
    """Apply this domain pack to a minimized same-organization snapshot."""
    return evaluate_pack(
        PACK_ID,
        PACK_NAME,
        CONTROLS,
        snapshot,
        organization_id,
        cache=cache,
    )

__all__ = [
    "CONTROL_FAMILY",
    "CONTROLS",
    "DOMAIN_CONTEXT",
    "PACK_ID",
    "PACK_NAME",
    "PACK_VERSION",
    "evaluate",
]
