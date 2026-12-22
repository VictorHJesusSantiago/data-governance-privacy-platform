"""Domain-specific operational controls for Public Services Workforce / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0761"
PACK_NAME = 'Public Services Workforce / Source register and connector provenance'
DOMAIN_CONTEXT = 'public services workforce'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0761-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='public services workforce: identify each registered source with an opaque key',
        recommendation='public services workforce: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0761-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='public services workforce: name each registered source for operational review',
        recommendation='public services workforce: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0761-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='public services workforce: keep source labels within the published catalog limit',
        recommendation='public services workforce: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0761-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='public services workforce: avoid duplicate source labels in the organization catalog',
        recommendation='public services workforce: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0761-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='public services workforce: assign an accountable owner to each source',
        recommendation='public services workforce: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0761-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='public services workforce: keep accountable source labels safely bounded',
        recommendation='public services workforce: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0761-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='public services workforce: use a registered local demonstration connector',
        recommendation='public services workforce: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0761-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='public services workforce: retain the explicit synthetic connector namespace',
        recommendation='public services workforce: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0761-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='public services workforce: keep connector identifiers within a bounded display size',
        recommendation='public services workforce: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0761-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='public services workforce: make simulated source status explicit and affirmative',
        recommendation='public services workforce: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0761-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='public services workforce: use a supported source lifecycle state',
        recommendation='public services workforce: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0761-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='public services workforce: preserve a parseable source registration timestamp',
        recommendation='public services workforce: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0761-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='public services workforce: preserve a parseable source update timestamp',
        recommendation='public services workforce: Use the service timestamp for source updates.',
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
