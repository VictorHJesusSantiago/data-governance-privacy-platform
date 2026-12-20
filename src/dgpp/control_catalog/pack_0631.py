"""Domain-specific operational controls for Logistics Support / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0631"
PACK_NAME = 'Logistics Support / Source register and connector provenance'
DOMAIN_CONTEXT = 'logistics support'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0631-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='logistics support: identify each registered source with an opaque key',
        recommendation='logistics support: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0631-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='logistics support: name each registered source for operational review',
        recommendation='logistics support: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0631-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='logistics support: keep source labels within the published catalog limit',
        recommendation='logistics support: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0631-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='logistics support: avoid duplicate source labels in the organization catalog',
        recommendation='logistics support: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0631-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='logistics support: assign an accountable owner to each source',
        recommendation='logistics support: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0631-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='logistics support: keep accountable source labels safely bounded',
        recommendation='logistics support: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0631-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='logistics support: use a registered local demonstration connector',
        recommendation='logistics support: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0631-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='logistics support: retain the explicit synthetic connector namespace',
        recommendation='logistics support: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0631-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='logistics support: keep connector identifiers within a bounded display size',
        recommendation='logistics support: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0631-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='logistics support: make simulated source status explicit and affirmative',
        recommendation='logistics support: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0631-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='logistics support: use a supported source lifecycle state',
        recommendation='logistics support: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0631-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='logistics support: preserve a parseable source registration timestamp',
        recommendation='logistics support: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0631-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='logistics support: preserve a parseable source update timestamp',
        recommendation='logistics support: Use the service timestamp for source updates.',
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
