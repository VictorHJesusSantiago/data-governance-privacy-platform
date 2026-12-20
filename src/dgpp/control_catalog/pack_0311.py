"""Domain-specific operational controls for Research Billing / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0311"
PACK_NAME = 'Research Billing / Source register and connector provenance'
DOMAIN_CONTEXT = 'research billing'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0311-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='research billing: identify each registered source with an opaque key',
        recommendation='research billing: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0311-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='research billing: name each registered source for operational review',
        recommendation='research billing: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0311-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='research billing: keep source labels within the published catalog limit',
        recommendation='research billing: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0311-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='research billing: avoid duplicate source labels in the organization catalog',
        recommendation='research billing: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0311-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='research billing: assign an accountable owner to each source',
        recommendation='research billing: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0311-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='research billing: keep accountable source labels safely bounded',
        recommendation='research billing: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0311-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='research billing: use a registered local demonstration connector',
        recommendation='research billing: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0311-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='research billing: retain the explicit synthetic connector namespace',
        recommendation='research billing: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0311-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='research billing: keep connector identifiers within a bounded display size',
        recommendation='research billing: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0311-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='research billing: make simulated source status explicit and affirmative',
        recommendation='research billing: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0311-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='research billing: use a supported source lifecycle state',
        recommendation='research billing: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0311-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='research billing: preserve a parseable source registration timestamp',
        recommendation='research billing: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0311-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='research billing: preserve a parseable source update timestamp',
        recommendation='research billing: Use the service timestamp for source updates.',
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
