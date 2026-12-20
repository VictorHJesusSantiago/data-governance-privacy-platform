"""Domain-specific operational controls for Education Workforce / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0561"
PACK_NAME = 'Education Workforce / Source register and connector provenance'
DOMAIN_CONTEXT = 'education workforce'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0561-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='education workforce: identify each registered source with an opaque key',
        recommendation='education workforce: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0561-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='education workforce: name each registered source for operational review',
        recommendation='education workforce: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0561-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='education workforce: keep source labels within the published catalog limit',
        recommendation='education workforce: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0561-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='education workforce: avoid duplicate source labels in the organization catalog',
        recommendation='education workforce: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0561-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='education workforce: assign an accountable owner to each source',
        recommendation='education workforce: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0561-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='education workforce: keep accountable source labels safely bounded',
        recommendation='education workforce: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0561-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='education workforce: use a registered local demonstration connector',
        recommendation='education workforce: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0561-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='education workforce: retain the explicit synthetic connector namespace',
        recommendation='education workforce: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0561-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='education workforce: keep connector identifiers within a bounded display size',
        recommendation='education workforce: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0561-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='education workforce: make simulated source status explicit and affirmative',
        recommendation='education workforce: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0561-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='education workforce: use a supported source lifecycle state',
        recommendation='education workforce: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0561-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='education workforce: preserve a parseable source registration timestamp',
        recommendation='education workforce: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0561-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='education workforce: preserve a parseable source update timestamp',
        recommendation='education workforce: Use the service timestamp for source updates.',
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
