"""Domain-specific operational controls for Manufacturing Analytics / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0841"
PACK_NAME = 'Manufacturing Analytics / Source register and connector provenance'
DOMAIN_CONTEXT = 'manufacturing analytics'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0841-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='manufacturing analytics: identify each registered source with an opaque key',
        recommendation='manufacturing analytics: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0841-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='manufacturing analytics: name each registered source for operational review',
        recommendation='manufacturing analytics: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0841-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='manufacturing analytics: keep source labels within the published catalog limit',
        recommendation='manufacturing analytics: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0841-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='manufacturing analytics: avoid duplicate source labels in the organization catalog',
        recommendation='manufacturing analytics: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0841-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='manufacturing analytics: assign an accountable owner to each source',
        recommendation='manufacturing analytics: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0841-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='manufacturing analytics: keep accountable source labels safely bounded',
        recommendation='manufacturing analytics: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0841-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='manufacturing analytics: use a registered local demonstration connector',
        recommendation='manufacturing analytics: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0841-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='manufacturing analytics: retain the explicit synthetic connector namespace',
        recommendation='manufacturing analytics: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0841-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='manufacturing analytics: keep connector identifiers within a bounded display size',
        recommendation='manufacturing analytics: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0841-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='manufacturing analytics: make simulated source status explicit and affirmative',
        recommendation='manufacturing analytics: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0841-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='manufacturing analytics: use a supported source lifecycle state',
        recommendation='manufacturing analytics: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0841-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='manufacturing analytics: preserve a parseable source registration timestamp',
        recommendation='manufacturing analytics: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0841-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='manufacturing analytics: preserve a parseable source update timestamp',
        recommendation='manufacturing analytics: Use the service timestamp for source updates.',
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
