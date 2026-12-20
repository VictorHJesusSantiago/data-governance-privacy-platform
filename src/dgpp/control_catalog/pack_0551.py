"""Domain-specific operational controls for Education Supplier / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0551"
PACK_NAME = 'Education Supplier / Source register and connector provenance'
DOMAIN_CONTEXT = 'education supplier'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0551-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='education supplier: identify each registered source with an opaque key',
        recommendation='education supplier: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0551-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='education supplier: name each registered source for operational review',
        recommendation='education supplier: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0551-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='education supplier: keep source labels within the published catalog limit',
        recommendation='education supplier: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0551-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='education supplier: avoid duplicate source labels in the organization catalog',
        recommendation='education supplier: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0551-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='education supplier: assign an accountable owner to each source',
        recommendation='education supplier: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0551-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='education supplier: keep accountable source labels safely bounded',
        recommendation='education supplier: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0551-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='education supplier: use a registered local demonstration connector',
        recommendation='education supplier: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0551-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='education supplier: retain the explicit synthetic connector namespace',
        recommendation='education supplier: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0551-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='education supplier: keep connector identifiers within a bounded display size',
        recommendation='education supplier: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0551-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='education supplier: make simulated source status explicit and affirmative',
        recommendation='education supplier: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0551-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='education supplier: use a supported source lifecycle state',
        recommendation='education supplier: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0551-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='education supplier: preserve a parseable source registration timestamp',
        recommendation='education supplier: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0551-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='education supplier: preserve a parseable source update timestamp',
        recommendation='education supplier: Use the service timestamp for source updates.',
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
