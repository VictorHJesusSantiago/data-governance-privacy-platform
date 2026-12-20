"""Domain-specific operational controls for Education Compliance / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0581"
PACK_NAME = 'Education Compliance / Source register and connector provenance'
DOMAIN_CONTEXT = 'education compliance'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0581-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='education compliance: identify each registered source with an opaque key',
        recommendation='education compliance: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0581-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='education compliance: name each registered source for operational review',
        recommendation='education compliance: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0581-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='education compliance: keep source labels within the published catalog limit',
        recommendation='education compliance: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0581-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='education compliance: avoid duplicate source labels in the organization catalog',
        recommendation='education compliance: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0581-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='education compliance: assign an accountable owner to each source',
        recommendation='education compliance: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0581-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='education compliance: keep accountable source labels safely bounded',
        recommendation='education compliance: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0581-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='education compliance: use a registered local demonstration connector',
        recommendation='education compliance: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0581-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='education compliance: retain the explicit synthetic connector namespace',
        recommendation='education compliance: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0581-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='education compliance: keep connector identifiers within a bounded display size',
        recommendation='education compliance: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0581-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='education compliance: make simulated source status explicit and affirmative',
        recommendation='education compliance: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0581-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='education compliance: use a supported source lifecycle state',
        recommendation='education compliance: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0581-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='education compliance: preserve a parseable source registration timestamp',
        recommendation='education compliance: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0581-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='education compliance: preserve a parseable source update timestamp',
        recommendation='education compliance: Use the service timestamp for source updates.',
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
