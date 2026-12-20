"""Domain-specific operational controls for Logistics Onboarding / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0601"
PACK_NAME = 'Logistics Onboarding / Source register and connector provenance'
DOMAIN_CONTEXT = 'logistics onboarding'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0601-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='logistics onboarding: identify each registered source with an opaque key',
        recommendation='logistics onboarding: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0601-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='logistics onboarding: name each registered source for operational review',
        recommendation='logistics onboarding: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0601-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='logistics onboarding: keep source labels within the published catalog limit',
        recommendation='logistics onboarding: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0601-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='logistics onboarding: avoid duplicate source labels in the organization catalog',
        recommendation='logistics onboarding: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0601-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='logistics onboarding: assign an accountable owner to each source',
        recommendation='logistics onboarding: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0601-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='logistics onboarding: keep accountable source labels safely bounded',
        recommendation='logistics onboarding: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0601-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='logistics onboarding: use a registered local demonstration connector',
        recommendation='logistics onboarding: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0601-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='logistics onboarding: retain the explicit synthetic connector namespace',
        recommendation='logistics onboarding: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0601-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='logistics onboarding: keep connector identifiers within a bounded display size',
        recommendation='logistics onboarding: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0601-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='logistics onboarding: make simulated source status explicit and affirmative',
        recommendation='logistics onboarding: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0601-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='logistics onboarding: use a supported source lifecycle state',
        recommendation='logistics onboarding: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0601-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='logistics onboarding: preserve a parseable source registration timestamp',
        recommendation='logistics onboarding: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0601-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='logistics onboarding: preserve a parseable source update timestamp',
        recommendation='logistics onboarding: Use the service timestamp for source updates.',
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
