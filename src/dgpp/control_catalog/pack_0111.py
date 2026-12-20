"""Domain-specific operational controls for Insurance Billing / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0111"
PACK_NAME = 'Insurance Billing / Source register and connector provenance'
DOMAIN_CONTEXT = 'insurance billing'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0111-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='insurance billing: identify each registered source with an opaque key',
        recommendation='insurance billing: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0111-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='insurance billing: name each registered source for operational review',
        recommendation='insurance billing: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0111-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='insurance billing: keep source labels within the published catalog limit',
        recommendation='insurance billing: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0111-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='insurance billing: avoid duplicate source labels in the organization catalog',
        recommendation='insurance billing: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0111-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='insurance billing: assign an accountable owner to each source',
        recommendation='insurance billing: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0111-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='insurance billing: keep accountable source labels safely bounded',
        recommendation='insurance billing: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0111-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='insurance billing: use a registered local demonstration connector',
        recommendation='insurance billing: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0111-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='insurance billing: retain the explicit synthetic connector namespace',
        recommendation='insurance billing: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0111-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='insurance billing: keep connector identifiers within a bounded display size',
        recommendation='insurance billing: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0111-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='insurance billing: make simulated source status explicit and affirmative',
        recommendation='insurance billing: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0111-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='insurance billing: use a supported source lifecycle state',
        recommendation='insurance billing: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0111-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='insurance billing: preserve a parseable source registration timestamp',
        recommendation='insurance billing: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0111-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='insurance billing: preserve a parseable source update timestamp',
        recommendation='insurance billing: Use the service timestamp for source updates.',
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
