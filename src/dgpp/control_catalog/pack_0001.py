"""Domain-specific operational controls for Banking Onboarding / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0001"
PACK_NAME = 'Banking Onboarding / Source register and connector provenance'
DOMAIN_CONTEXT = 'banking onboarding'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0001-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='banking onboarding: identify each registered source with an opaque key',
        recommendation='banking onboarding: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0001-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='banking onboarding: name each registered source for operational review',
        recommendation='banking onboarding: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0001-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='banking onboarding: keep source labels within the published catalog limit',
        recommendation='banking onboarding: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0001-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='banking onboarding: avoid duplicate source labels in the organization catalog',
        recommendation='banking onboarding: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0001-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='banking onboarding: assign an accountable owner to each source',
        recommendation='banking onboarding: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0001-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='banking onboarding: keep accountable source labels safely bounded',
        recommendation='banking onboarding: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0001-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='banking onboarding: use a registered local demonstration connector',
        recommendation='banking onboarding: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0001-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='banking onboarding: retain the explicit synthetic connector namespace',
        recommendation='banking onboarding: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0001-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='banking onboarding: keep connector identifiers within a bounded display size',
        recommendation='banking onboarding: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0001-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='banking onboarding: make simulated source status explicit and affirmative',
        recommendation='banking onboarding: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0001-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='banking onboarding: use a supported source lifecycle state',
        recommendation='banking onboarding: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0001-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='banking onboarding: preserve a parseable source registration timestamp',
        recommendation='banking onboarding: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0001-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='banking onboarding: preserve a parseable source update timestamp',
        recommendation='banking onboarding: Use the service timestamp for source updates.',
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
