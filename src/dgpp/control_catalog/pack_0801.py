"""Domain-specific operational controls for Manufacturing Onboarding / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0801"
PACK_NAME = 'Manufacturing Onboarding / Source register and connector provenance'
DOMAIN_CONTEXT = 'manufacturing onboarding'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0801-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='manufacturing onboarding: identify each registered source with an opaque key',
        recommendation='manufacturing onboarding: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0801-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='manufacturing onboarding: name each registered source for operational review',
        recommendation='manufacturing onboarding: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0801-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='manufacturing onboarding: keep source labels within the published catalog limit',
        recommendation='manufacturing onboarding: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0801-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='manufacturing onboarding: avoid duplicate source labels in the organization catalog',
        recommendation='manufacturing onboarding: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0801-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='manufacturing onboarding: assign an accountable owner to each source',
        recommendation='manufacturing onboarding: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0801-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='manufacturing onboarding: keep accountable source labels safely bounded',
        recommendation='manufacturing onboarding: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0801-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='manufacturing onboarding: use a registered local demonstration connector',
        recommendation='manufacturing onboarding: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0801-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='manufacturing onboarding: retain the explicit synthetic connector namespace',
        recommendation='manufacturing onboarding: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0801-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='manufacturing onboarding: keep connector identifiers within a bounded display size',
        recommendation='manufacturing onboarding: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0801-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='manufacturing onboarding: make simulated source status explicit and affirmative',
        recommendation='manufacturing onboarding: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0801-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='manufacturing onboarding: use a supported source lifecycle state',
        recommendation='manufacturing onboarding: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0801-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='manufacturing onboarding: preserve a parseable source registration timestamp',
        recommendation='manufacturing onboarding: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0801-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='manufacturing onboarding: preserve a parseable source update timestamp',
        recommendation='manufacturing onboarding: Use the service timestamp for source updates.',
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
