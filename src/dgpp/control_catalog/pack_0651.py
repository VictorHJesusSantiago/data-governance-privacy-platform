"""Domain-specific operational controls for Logistics Supplier / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0651"
PACK_NAME = 'Logistics Supplier / Source register and connector provenance'
DOMAIN_CONTEXT = 'logistics supplier'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0651-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='logistics supplier: identify each registered source with an opaque key',
        recommendation='logistics supplier: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0651-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='logistics supplier: name each registered source for operational review',
        recommendation='logistics supplier: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0651-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='logistics supplier: keep source labels within the published catalog limit',
        recommendation='logistics supplier: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0651-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='logistics supplier: avoid duplicate source labels in the organization catalog',
        recommendation='logistics supplier: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0651-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='logistics supplier: assign an accountable owner to each source',
        recommendation='logistics supplier: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0651-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='logistics supplier: keep accountable source labels safely bounded',
        recommendation='logistics supplier: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0651-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='logistics supplier: use a registered local demonstration connector',
        recommendation='logistics supplier: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0651-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='logistics supplier: retain the explicit synthetic connector namespace',
        recommendation='logistics supplier: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0651-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='logistics supplier: keep connector identifiers within a bounded display size',
        recommendation='logistics supplier: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0651-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='logistics supplier: make simulated source status explicit and affirmative',
        recommendation='logistics supplier: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0651-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='logistics supplier: use a supported source lifecycle state',
        recommendation='logistics supplier: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0651-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='logistics supplier: preserve a parseable source registration timestamp',
        recommendation='logistics supplier: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0651-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='logistics supplier: preserve a parseable source update timestamp',
        recommendation='logistics supplier: Use the service timestamp for source updates.',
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
