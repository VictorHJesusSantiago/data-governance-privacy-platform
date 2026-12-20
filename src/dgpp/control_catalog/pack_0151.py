"""Domain-specific operational controls for Insurance Supplier / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0151"
PACK_NAME = 'Insurance Supplier / Source register and connector provenance'
DOMAIN_CONTEXT = 'insurance supplier'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0151-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='insurance supplier: identify each registered source with an opaque key',
        recommendation='insurance supplier: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0151-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='insurance supplier: name each registered source for operational review',
        recommendation='insurance supplier: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0151-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='insurance supplier: keep source labels within the published catalog limit',
        recommendation='insurance supplier: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0151-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='insurance supplier: avoid duplicate source labels in the organization catalog',
        recommendation='insurance supplier: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0151-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='insurance supplier: assign an accountable owner to each source',
        recommendation='insurance supplier: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0151-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='insurance supplier: keep accountable source labels safely bounded',
        recommendation='insurance supplier: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0151-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='insurance supplier: use a registered local demonstration connector',
        recommendation='insurance supplier: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0151-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='insurance supplier: retain the explicit synthetic connector namespace',
        recommendation='insurance supplier: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0151-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='insurance supplier: keep connector identifiers within a bounded display size',
        recommendation='insurance supplier: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0151-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='insurance supplier: make simulated source status explicit and affirmative',
        recommendation='insurance supplier: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0151-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='insurance supplier: use a supported source lifecycle state',
        recommendation='insurance supplier: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0151-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='insurance supplier: preserve a parseable source registration timestamp',
        recommendation='insurance supplier: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0151-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='insurance supplier: preserve a parseable source update timestamp',
        recommendation='insurance supplier: Use the service timestamp for source updates.',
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
