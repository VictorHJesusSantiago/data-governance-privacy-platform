"""Domain-specific operational controls for Manufacturing Workforce / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0861"
PACK_NAME = 'Manufacturing Workforce / Source register and connector provenance'
DOMAIN_CONTEXT = 'manufacturing workforce'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0861-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='manufacturing workforce: identify each registered source with an opaque key',
        recommendation='manufacturing workforce: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0861-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='manufacturing workforce: name each registered source for operational review',
        recommendation='manufacturing workforce: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0861-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='manufacturing workforce: keep source labels within the published catalog limit',
        recommendation='manufacturing workforce: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0861-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='manufacturing workforce: avoid duplicate source labels in the organization catalog',
        recommendation='manufacturing workforce: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0861-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='manufacturing workforce: assign an accountable owner to each source',
        recommendation='manufacturing workforce: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0861-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='manufacturing workforce: keep accountable source labels safely bounded',
        recommendation='manufacturing workforce: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0861-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='manufacturing workforce: use a registered local demonstration connector',
        recommendation='manufacturing workforce: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0861-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='manufacturing workforce: retain the explicit synthetic connector namespace',
        recommendation='manufacturing workforce: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0861-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='manufacturing workforce: keep connector identifiers within a bounded display size',
        recommendation='manufacturing workforce: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0861-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='manufacturing workforce: make simulated source status explicit and affirmative',
        recommendation='manufacturing workforce: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0861-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='manufacturing workforce: use a supported source lifecycle state',
        recommendation='manufacturing workforce: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0861-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='manufacturing workforce: preserve a parseable source registration timestamp',
        recommendation='manufacturing workforce: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0861-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='manufacturing workforce: preserve a parseable source update timestamp',
        recommendation='manufacturing workforce: Use the service timestamp for source updates.',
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
