"""Domain-specific operational controls for Healthcare Compliance / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0281"
PACK_NAME = 'Healthcare Compliance / Source register and connector provenance'
DOMAIN_CONTEXT = 'healthcare compliance'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0281-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='healthcare compliance: identify each registered source with an opaque key',
        recommendation='healthcare compliance: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0281-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='healthcare compliance: name each registered source for operational review',
        recommendation='healthcare compliance: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0281-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='healthcare compliance: keep source labels within the published catalog limit',
        recommendation='healthcare compliance: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0281-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='healthcare compliance: avoid duplicate source labels in the organization catalog',
        recommendation='healthcare compliance: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0281-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='healthcare compliance: assign an accountable owner to each source',
        recommendation='healthcare compliance: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0281-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='healthcare compliance: keep accountable source labels safely bounded',
        recommendation='healthcare compliance: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0281-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='healthcare compliance: use a registered local demonstration connector',
        recommendation='healthcare compliance: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0281-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='healthcare compliance: retain the explicit synthetic connector namespace',
        recommendation='healthcare compliance: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0281-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='healthcare compliance: keep connector identifiers within a bounded display size',
        recommendation='healthcare compliance: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0281-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='healthcare compliance: make simulated source status explicit and affirmative',
        recommendation='healthcare compliance: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0281-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='healthcare compliance: use a supported source lifecycle state',
        recommendation='healthcare compliance: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0281-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='healthcare compliance: preserve a parseable source registration timestamp',
        recommendation='healthcare compliance: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0281-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='healthcare compliance: preserve a parseable source update timestamp',
        recommendation='healthcare compliance: Use the service timestamp for source updates.',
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
