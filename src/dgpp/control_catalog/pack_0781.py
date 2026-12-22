"""Domain-specific operational controls for Public Services Compliance / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0781"
PACK_NAME = 'Public Services Compliance / Source register and connector provenance'
DOMAIN_CONTEXT = 'public services compliance'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0781-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='public services compliance: identify each registered source with an opaque key',
        recommendation='public services compliance: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0781-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='public services compliance: name each registered source for operational review',
        recommendation='public services compliance: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0781-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='public services compliance: keep source labels within the published catalog limit',
        recommendation='public services compliance: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0781-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='public services compliance: avoid duplicate source labels in the organization catalog',
        recommendation='public services compliance: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0781-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='public services compliance: assign an accountable owner to each source',
        recommendation='public services compliance: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0781-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='public services compliance: keep accountable source labels safely bounded',
        recommendation='public services compliance: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0781-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='public services compliance: use a registered local demonstration connector',
        recommendation='public services compliance: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0781-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='public services compliance: retain the explicit synthetic connector namespace',
        recommendation='public services compliance: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0781-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='public services compliance: keep connector identifiers within a bounded display size',
        recommendation='public services compliance: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0781-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='public services compliance: make simulated source status explicit and affirmative',
        recommendation='public services compliance: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0781-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='public services compliance: use a supported source lifecycle state',
        recommendation='public services compliance: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0781-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='public services compliance: preserve a parseable source registration timestamp',
        recommendation='public services compliance: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0781-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='public services compliance: preserve a parseable source update timestamp',
        recommendation='public services compliance: Use the service timestamp for source updates.',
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
