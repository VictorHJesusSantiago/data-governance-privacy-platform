"""Domain-specific operational controls for Manufacturing Billing / Source register and connector provenance."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0811"
PACK_NAME = 'Manufacturing Billing / Source register and connector provenance'
DOMAIN_CONTEXT = 'manufacturing billing'
CONTROL_FAMILY = 'source_register'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0811-01",
        collection='sources',
        path='id',
        operator='synthetic_id',
        expected=None,
        severity='medium',
        objective='manufacturing billing: identify each registered source with an opaque key',
        recommendation='manufacturing billing: Keep source identifiers system generated.',
    ),
    ControlCheck(
        check_id="DGC-0811-02",
        collection='sources',
        path='name',
        operator='present',
        expected=None,
        severity='medium',
        objective='manufacturing billing: name each registered source for operational review',
        recommendation='manufacturing billing: Assign a clear bounded source name.',
    ),
    ControlCheck(
        check_id="DGC-0811-03",
        collection='sources',
        path='name',
        operator='max_length',
        expected=120,
        severity='low',
        objective='manufacturing billing: keep source labels within the published catalog limit',
        recommendation='manufacturing billing: Shorten labels that exceed the interface limit.',
    ),
    ControlCheck(
        check_id="DGC-0811-04",
        collection='sources',
        path='name',
        operator='unique',
        expected=None,
        severity='high',
        objective='manufacturing billing: avoid duplicate source labels in the organization catalog',
        recommendation='manufacturing billing: Resolve duplicate labels before source onboarding.',
    ),
    ControlCheck(
        check_id="DGC-0811-05",
        collection='sources',
        path='owner',
        operator='present',
        expected=None,
        severity='high',
        objective='manufacturing billing: assign an accountable owner to each source',
        recommendation='manufacturing billing: Set the responsible source steward.',
    ),
    ControlCheck(
        check_id="DGC-0811-06",
        collection='sources',
        path='owner',
        operator='max_length',
        expected=120,
        severity='low',
        objective='manufacturing billing: keep accountable source labels safely bounded',
        recommendation='manufacturing billing: Use the approved short display name.',
    ),
    ControlCheck(
        check_id="DGC-0811-07",
        collection='sources',
        path='connector_id',
        operator='one_of',
        expected=('synthetic_csv', 'synthetic_events'),
        severity='high',
        objective='manufacturing billing: use a registered local demonstration connector',
        recommendation='manufacturing billing: Select a connector shown as simulated in the catalog.',
    ),
    ControlCheck(
        check_id="DGC-0811-08",
        collection='sources',
        path='connector_id',
        operator='prefix',
        expected='synthetic_',
        severity='high',
        objective='manufacturing billing: retain the explicit synthetic connector namespace',
        recommendation='manufacturing billing: Keep this demonstration connected only to synthetic fixtures.',
    ),
    ControlCheck(
        check_id="DGC-0811-09",
        collection='sources',
        path='connector_id',
        operator='max_length',
        expected=40,
        severity='low',
        objective='manufacturing billing: keep connector identifiers within a bounded display size',
        recommendation='manufacturing billing: Use a registered short connector identifier.',
    ),
    ControlCheck(
        check_id="DGC-0811-10",
        collection='sources',
        path='simulated',
        operator='bool_true',
        expected=True,
        severity='critical',
        objective='manufacturing billing: make simulated source status explicit and affirmative',
        recommendation='manufacturing billing: Only register the bundled local simulated connector.',
    ),
    ControlCheck(
        check_id="DGC-0811-11",
        collection='sources',
        path='status',
        operator='one_of',
        expected=('available', 'paused'),
        severity='medium',
        objective='manufacturing billing: use a supported source lifecycle state',
        recommendation='manufacturing billing: Choose an available or paused status.',
    ),
    ControlCheck(
        check_id="DGC-0811-12",
        collection='sources',
        path='created_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='manufacturing billing: preserve a parseable source registration timestamp',
        recommendation='manufacturing billing: Use the service timestamp for source registration.',
    ),
    ControlCheck(
        check_id="DGC-0811-13",
        collection='sources',
        path='updated_at',
        operator='iso8601',
        expected=None,
        severity='low',
        objective='manufacturing billing: preserve a parseable source update timestamp',
        recommendation='manufacturing billing: Use the service timestamp for source updates.',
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
