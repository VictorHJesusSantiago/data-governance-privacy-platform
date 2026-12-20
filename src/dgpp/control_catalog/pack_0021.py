"""Domain-specific operational controls for Banking Claims / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0021"
PACK_NAME = 'Banking Claims / Source register and connector provenance'
DOMAIN_CONTEXT = 'banking claims'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0021-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='banking claims: identify each registered source with an opaque key',
        recommendation='banking claims: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0021-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='banking claims: name each registered source for operational review',
        recommendation='banking claims: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0021-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='banking claims: keep source labels within the published catalog limit',
        recommendation='banking claims: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0021-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='banking claims: avoid duplicate source labels in the organization catalog',
        recommendation='banking claims: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0021-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='banking claims: assign an accountable owner to each source',
        recommendation='banking claims: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0021-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='banking claims: keep accountable source labels safely bounded',
        recommendation='banking claims: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0021-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='banking claims: use a registered local demonstration connector',
        recommendation='banking claims: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0021-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='banking claims: retain the explicit synthetic connector namespace',
        recommendation='banking claims: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0021-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='banking claims: keep connector identifiers within a bounded display size',
        recommendation='banking claims: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0021-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='banking claims: make simulated source status explicit and affirmative',
        recommendation='banking claims: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0021-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='banking claims: use a supported source lifecycle state',
        recommendation='banking claims: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0021-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='banking claims: preserve a parseable source registration timestamp',
        recommendation='banking claims: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0021-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='banking claims: preserve a parseable source update timestamp',
        recommendation='banking claims: Use the service timestamp for source updates.',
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
