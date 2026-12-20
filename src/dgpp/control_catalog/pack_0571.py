"""Domain-specific operational controls for Education Events / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0571"
PACK_NAME = 'Education Events / Source register and connector provenance'
DOMAIN_CONTEXT = 'education events'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0571-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='education events: identify each registered source with an opaque key',
        recommendation='education events: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0571-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='education events: name each registered source for operational review',
        recommendation='education events: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0571-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='education events: keep source labels within the published catalog limit',
        recommendation='education events: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0571-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='education events: avoid duplicate source labels in the organization catalog',
        recommendation='education events: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0571-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='education events: assign an accountable owner to each source',
        recommendation='education events: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0571-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='education events: keep accountable source labels safely bounded',
        recommendation='education events: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0571-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='education events: use a registered local demonstration connector',
        recommendation='education events: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0571-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='education events: retain the explicit synthetic connector namespace',
        recommendation='education events: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0571-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='education events: keep connector identifiers within a bounded display size',
        recommendation='education events: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0571-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='education events: make simulated source status explicit and affirmative',
        recommendation='education events: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0571-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='education events: use a supported source lifecycle state',
        recommendation='education events: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0571-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='education events: preserve a parseable source registration timestamp',
        recommendation='education events: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0571-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='education events: preserve a parseable source update timestamp',
        recommendation='education events: Use the service timestamp for source updates.',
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
