"""Domain-specific operational controls for Public Services Analytics / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0741"
PACK_NAME = 'Public Services Analytics / Source register and connector provenance'
DOMAIN_CONTEXT = 'public services analytics'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0741-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='public services analytics: identify each registered source with an opaque key',
        recommendation='public services analytics: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0741-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='public services analytics: name each registered source for operational review',
        recommendation='public services analytics: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0741-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='public services analytics: keep source labels within the published catalog limit',
        recommendation='public services analytics: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0741-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='public services analytics: avoid duplicate source labels in the organization catalog',
        recommendation='public services analytics: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0741-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='public services analytics: assign an accountable owner to each source',
        recommendation='public services analytics: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0741-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='public services analytics: keep accountable source labels safely bounded',
        recommendation='public services analytics: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0741-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='public services analytics: use a registered local demonstration connector',
        recommendation='public services analytics: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0741-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='public services analytics: retain the explicit synthetic connector namespace',
        recommendation='public services analytics: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0741-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='public services analytics: keep connector identifiers within a bounded display size',
        recommendation='public services analytics: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0741-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='public services analytics: make simulated source status explicit and affirmative',
        recommendation='public services analytics: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0741-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='public services analytics: use a supported source lifecycle state',
        recommendation='public services analytics: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0741-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='public services analytics: preserve a parseable source registration timestamp',
        recommendation='public services analytics: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0741-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='public services analytics: preserve a parseable source update timestamp',
        recommendation='public services analytics: Use the service timestamp for source updates.',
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
