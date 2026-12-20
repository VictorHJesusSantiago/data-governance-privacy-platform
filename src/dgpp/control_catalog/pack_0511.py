"""Domain-specific operational controls for Education Billing / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0511"
PACK_NAME = 'Education Billing / Source register and connector provenance'
DOMAIN_CONTEXT = 'education billing'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0511-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='education billing: identify each registered source with an opaque key',
        recommendation='education billing: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0511-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='education billing: name each registered source for operational review',
        recommendation='education billing: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0511-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='education billing: keep source labels within the published catalog limit',
        recommendation='education billing: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0511-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='education billing: avoid duplicate source labels in the organization catalog',
        recommendation='education billing: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0511-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='education billing: assign an accountable owner to each source',
        recommendation='education billing: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0511-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='education billing: keep accountable source labels safely bounded',
        recommendation='education billing: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0511-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='education billing: use a registered local demonstration connector',
        recommendation='education billing: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0511-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='education billing: retain the explicit synthetic connector namespace',
        recommendation='education billing: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0511-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='education billing: keep connector identifiers within a bounded display size',
        recommendation='education billing: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0511-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='education billing: make simulated source status explicit and affirmative',
        recommendation='education billing: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0511-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='education billing: use a supported source lifecycle state',
        recommendation='education billing: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0511-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='education billing: preserve a parseable source registration timestamp',
        recommendation='education billing: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0511-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='education billing: preserve a parseable source update timestamp',
        recommendation='education billing: Use the service timestamp for source updates.',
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
