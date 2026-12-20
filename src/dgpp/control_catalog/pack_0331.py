"""Domain-specific operational controls for Research Support / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0331"
PACK_NAME = 'Research Support / Source register and connector provenance'
DOMAIN_CONTEXT = 'research support'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0331-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='research support: identify each registered source with an opaque key',
        recommendation='research support: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0331-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='research support: name each registered source for operational review',
        recommendation='research support: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0331-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='research support: keep source labels within the published catalog limit',
        recommendation='research support: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0331-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='research support: avoid duplicate source labels in the organization catalog',
        recommendation='research support: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0331-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='research support: assign an accountable owner to each source',
        recommendation='research support: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0331-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='research support: keep accountable source labels safely bounded',
        recommendation='research support: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0331-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='research support: use a registered local demonstration connector',
        recommendation='research support: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0331-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='research support: retain the explicit synthetic connector namespace',
        recommendation='research support: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0331-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='research support: keep connector identifiers within a bounded display size',
        recommendation='research support: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0331-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='research support: make simulated source status explicit and affirmative',
        recommendation='research support: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0331-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='research support: use a supported source lifecycle state',
        recommendation='research support: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0331-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='research support: preserve a parseable source registration timestamp',
        recommendation='research support: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0331-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='research support: preserve a parseable source update timestamp',
        recommendation='research support: Use the service timestamp for source updates.',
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
