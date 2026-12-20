"""Domain-specific operational controls for Research Supplier / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0351"
PACK_NAME = 'Research Supplier / Source register and connector provenance'
DOMAIN_CONTEXT = 'research supplier'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0351-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='research supplier: identify each registered source with an opaque key',
        recommendation='research supplier: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0351-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='research supplier: name each registered source for operational review',
        recommendation='research supplier: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0351-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='research supplier: keep source labels within the published catalog limit',
        recommendation='research supplier: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0351-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='research supplier: avoid duplicate source labels in the organization catalog',
        recommendation='research supplier: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0351-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='research supplier: assign an accountable owner to each source',
        recommendation='research supplier: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0351-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='research supplier: keep accountable source labels safely bounded',
        recommendation='research supplier: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0351-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='research supplier: use a registered local demonstration connector',
        recommendation='research supplier: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0351-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='research supplier: retain the explicit synthetic connector namespace',
        recommendation='research supplier: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0351-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='research supplier: keep connector identifiers within a bounded display size',
        recommendation='research supplier: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0351-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='research supplier: make simulated source status explicit and affirmative',
        recommendation='research supplier: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0351-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='research supplier: use a supported source lifecycle state',
        recommendation='research supplier: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0351-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='research supplier: preserve a parseable source registration timestamp',
        recommendation='research supplier: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0351-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='research supplier: preserve a parseable source update timestamp',
        recommendation='research supplier: Use the service timestamp for source updates.',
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
