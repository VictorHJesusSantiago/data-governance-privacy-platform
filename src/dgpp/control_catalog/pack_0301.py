"""Domain-specific operational controls for Research Onboarding / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0301"
PACK_NAME = 'Research Onboarding / Source register and connector provenance'
DOMAIN_CONTEXT = 'research onboarding'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0301-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='research onboarding: identify each registered source with an opaque key',
        recommendation='research onboarding: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0301-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='research onboarding: name each registered source for operational review',
        recommendation='research onboarding: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0301-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='research onboarding: keep source labels within the published catalog limit',
        recommendation='research onboarding: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0301-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='research onboarding: avoid duplicate source labels in the organization catalog',
        recommendation='research onboarding: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0301-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='research onboarding: assign an accountable owner to each source',
        recommendation='research onboarding: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0301-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='research onboarding: keep accountable source labels safely bounded',
        recommendation='research onboarding: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0301-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='research onboarding: use a registered local demonstration connector',
        recommendation='research onboarding: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0301-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='research onboarding: retain the explicit synthetic connector namespace',
        recommendation='research onboarding: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0301-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='research onboarding: keep connector identifiers within a bounded display size',
        recommendation='research onboarding: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0301-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='research onboarding: make simulated source status explicit and affirmative',
        recommendation='research onboarding: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0301-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='research onboarding: use a supported source lifecycle state',
        recommendation='research onboarding: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0301-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='research onboarding: preserve a parseable source registration timestamp',
        recommendation='research onboarding: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0301-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='research onboarding: preserve a parseable source update timestamp',
        recommendation='research onboarding: Use the service timestamp for source updates.',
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
