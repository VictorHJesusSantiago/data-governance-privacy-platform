"""Domain-specific operational controls for Energy Compliance / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0981"
PACK_NAME = 'Energy Compliance / Source register and connector provenance'
DOMAIN_CONTEXT = 'energy compliance'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0981-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='energy compliance: identify each registered source with an opaque key',
        recommendation='energy compliance: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0981-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='energy compliance: name each registered source for operational review',
        recommendation='energy compliance: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0981-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='energy compliance: keep source labels within the published catalog limit',
        recommendation='energy compliance: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0981-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='energy compliance: avoid duplicate source labels in the organization catalog',
        recommendation='energy compliance: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0981-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='energy compliance: assign an accountable owner to each source',
        recommendation='energy compliance: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0981-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='energy compliance: keep accountable source labels safely bounded',
        recommendation='energy compliance: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0981-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='energy compliance: use a registered local demonstration connector',
        recommendation='energy compliance: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0981-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='energy compliance: retain the explicit synthetic connector namespace',
        recommendation='energy compliance: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0981-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='energy compliance: keep connector identifiers within a bounded display size',
        recommendation='energy compliance: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0981-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='energy compliance: make simulated source status explicit and affirmative',
        recommendation='energy compliance: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0981-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='energy compliance: use a supported source lifecycle state',
        recommendation='energy compliance: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0981-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='energy compliance: preserve a parseable source registration timestamp',
        recommendation='energy compliance: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0981-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='energy compliance: preserve a parseable source update timestamp',
        recommendation='energy compliance: Use the service timestamp for source updates.',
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
