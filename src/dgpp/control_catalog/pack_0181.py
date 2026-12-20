"""Domain-specific operational controls for Insurance Compliance / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0181"
PACK_NAME = 'Insurance Compliance / Source register and connector provenance'
DOMAIN_CONTEXT = 'insurance compliance'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0181-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='insurance compliance: identify each registered source with an opaque key',
        recommendation='insurance compliance: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0181-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='insurance compliance: name each registered source for operational review',
        recommendation='insurance compliance: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0181-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='insurance compliance: keep source labels within the published catalog limit',
        recommendation='insurance compliance: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0181-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='insurance compliance: avoid duplicate source labels in the organization catalog',
        recommendation='insurance compliance: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0181-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='insurance compliance: assign an accountable owner to each source',
        recommendation='insurance compliance: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0181-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='insurance compliance: keep accountable source labels safely bounded',
        recommendation='insurance compliance: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0181-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='insurance compliance: use a registered local demonstration connector',
        recommendation='insurance compliance: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0181-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='insurance compliance: retain the explicit synthetic connector namespace',
        recommendation='insurance compliance: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0181-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='insurance compliance: keep connector identifiers within a bounded display size',
        recommendation='insurance compliance: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0181-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='insurance compliance: make simulated source status explicit and affirmative',
        recommendation='insurance compliance: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0181-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='insurance compliance: use a supported source lifecycle state',
        recommendation='insurance compliance: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0181-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='insurance compliance: preserve a parseable source registration timestamp',
        recommendation='insurance compliance: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0181-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='insurance compliance: preserve a parseable source update timestamp',
        recommendation='insurance compliance: Use the service timestamp for source updates.',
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
