"""Domain-specific operational controls for Logistics Reporting / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0691"
PACK_NAME = 'Logistics Reporting / Source register and connector provenance'
DOMAIN_CONTEXT = 'logistics reporting'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0691-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='logistics reporting: identify each registered source with an opaque key',
        recommendation='logistics reporting: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0691-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='logistics reporting: name each registered source for operational review',
        recommendation='logistics reporting: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0691-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='logistics reporting: keep source labels within the published catalog limit',
        recommendation='logistics reporting: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0691-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='logistics reporting: avoid duplicate source labels in the organization catalog',
        recommendation='logistics reporting: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0691-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='logistics reporting: assign an accountable owner to each source',
        recommendation='logistics reporting: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0691-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='logistics reporting: keep accountable source labels safely bounded',
        recommendation='logistics reporting: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0691-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='logistics reporting: use a registered local demonstration connector',
        recommendation='logistics reporting: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0691-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='logistics reporting: retain the explicit synthetic connector namespace',
        recommendation='logistics reporting: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0691-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='logistics reporting: keep connector identifiers within a bounded display size',
        recommendation='logistics reporting: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0691-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='logistics reporting: make simulated source status explicit and affirmative',
        recommendation='logistics reporting: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0691-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='logistics reporting: use a supported source lifecycle state',
        recommendation='logistics reporting: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0691-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='logistics reporting: preserve a parseable source registration timestamp',
        recommendation='logistics reporting: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0691-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='logistics reporting: preserve a parseable source update timestamp',
        recommendation='logistics reporting: Use the service timestamp for source updates.',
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
