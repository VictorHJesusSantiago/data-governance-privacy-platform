"""Domain-specific operational controls for Energy Workforce / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0961"
PACK_NAME = 'Energy Workforce / Source register and connector provenance'
DOMAIN_CONTEXT = 'energy workforce'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0961-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='energy workforce: identify each registered source with an opaque key',
        recommendation='energy workforce: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0961-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='energy workforce: name each registered source for operational review',
        recommendation='energy workforce: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0961-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='energy workforce: keep source labels within the published catalog limit',
        recommendation='energy workforce: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0961-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='energy workforce: avoid duplicate source labels in the organization catalog',
        recommendation='energy workforce: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0961-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='energy workforce: assign an accountable owner to each source',
        recommendation='energy workforce: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0961-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='energy workforce: keep accountable source labels safely bounded',
        recommendation='energy workforce: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0961-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='energy workforce: use a registered local demonstration connector',
        recommendation='energy workforce: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0961-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='energy workforce: retain the explicit synthetic connector namespace',
        recommendation='energy workforce: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0961-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='energy workforce: keep connector identifiers within a bounded display size',
        recommendation='energy workforce: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0961-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='energy workforce: make simulated source status explicit and affirmative',
        recommendation='energy workforce: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0961-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='energy workforce: use a supported source lifecycle state',
        recommendation='energy workforce: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0961-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='energy workforce: preserve a parseable source registration timestamp',
        recommendation='energy workforce: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0961-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='energy workforce: preserve a parseable source update timestamp',
        recommendation='energy workforce: Use the service timestamp for source updates.',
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
