"""Domain-specific operational controls for Banking Reporting / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0091"
PACK_NAME = 'Banking Reporting / Source register and connector provenance'
DOMAIN_CONTEXT = 'banking reporting'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0091-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='banking reporting: identify each registered source with an opaque key',
        recommendation='banking reporting: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0091-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='banking reporting: name each registered source for operational review',
        recommendation='banking reporting: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0091-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='banking reporting: keep source labels within the published catalog limit',
        recommendation='banking reporting: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0091-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='banking reporting: avoid duplicate source labels in the organization catalog',
        recommendation='banking reporting: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0091-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='banking reporting: assign an accountable owner to each source',
        recommendation='banking reporting: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0091-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='banking reporting: keep accountable source labels safely bounded',
        recommendation='banking reporting: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0091-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='banking reporting: use a registered local demonstration connector',
        recommendation='banking reporting: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0091-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='banking reporting: retain the explicit synthetic connector namespace',
        recommendation='banking reporting: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0091-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='banking reporting: keep connector identifiers within a bounded display size',
        recommendation='banking reporting: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0091-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='banking reporting: make simulated source status explicit and affirmative',
        recommendation='banking reporting: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0091-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='banking reporting: use a supported source lifecycle state',
        recommendation='banking reporting: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0091-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='banking reporting: preserve a parseable source registration timestamp',
        recommendation='banking reporting: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0091-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='banking reporting: preserve a parseable source update timestamp',
        recommendation='banking reporting: Use the service timestamp for source updates.',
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
