"""Domain-specific operational controls for Banking Supplier / Consent, rights request, impact, and approval lifecycle."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0060"
PACK_NAME = 'Banking Supplier / Consent, rights request, impact, and approval lifecycle'
DOMAIN_CONTEXT = 'banking supplier'
CONTROL_FAMILY = 'privacy_lifecycle'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0060-01",
        collection='privacy_requests',
        path='request_type',
        operator='one_of',
        expected=('access', 'deletion'),
        severity='high',
        objective='banking supplier: use an explicit supported rights request type',
        recommendation='banking supplier: Classify the request before routing it.',
    ),
    ControlCheck(
        check_id="DGC-0060-02",
        collection='privacy_requests',
        path='status',
        operator='one_of',
        expected=('pending_approval', 'approved', 'denied'),
        severity='high',
        objective='banking supplier: keep request lifecycle state within approved transitions',
        recommendation='banking supplier: Use the service decision workflow.',
    ),
    ControlCheck(
        check_id="DGC-0060-03",
        collection='privacy_requests',
        path='received_at',
        operator='iso8601',
        expected=None,
        severity='medium',
        objective='banking supplier: preserve the request intake timestamp',
        recommendation='banking supplier: Use the service timestamp.',
    ),
    ControlCheck(
        check_id="DGC-0060-04",
        collection='privacy_requests',
        path='due_in_days',
        operator='integer_range',
        expected=(1, 365),
        severity='medium',
        objective='banking supplier: keep the operational due interval within its configured bound',
        recommendation='banking supplier: Choose a supported review interval.',
    ),
    ControlCheck(
        check_id="DGC-0060-05",
        collection='privacy_requests',
        path='approval_id',
        operator='synthetic_id',
        expected=None,
        severity='high',
        objective='banking supplier: link a request to its scoped approval record',
        recommendation='banking supplier: Create the linked approval with the request workflow.',
    ),
    ControlCheck(
        check_id="DGC-0060-06",
        collection='approvals',
        path='status',
        operator='one_of',
        expected=('pending', 'approved', 'denied'),
        severity='high',
        objective='banking supplier: keep linked reviewer decisions in a supported approval state',
        recommendation='banking supplier: Complete the approval workflow with an authorized reviewer.',
    ),
    ControlCheck(
        check_id="DGC-0060-07",
        collection='approvals',
        path='decision',
        operator='one_of',
        expected=(None, 'approve', 'deny'),
        severity='high',
        objective='banking supplier: retain a supported outcome or an open human decision',
        recommendation='banking supplier: Use the explicit approve or deny action.',
    ),
    ControlCheck(
        check_id="DGC-0060-08",
        collection='approvals',
        path='reason_code',
        operator='one_of',
        expected=(None, 'evidence_verified', 'scope_confirmed', 'not_in_scope', 'duplicate_request'),
        severity='medium',
        objective='banking supplier: use a supported reason when an approval is decided',
        recommendation='banking supplier: Select a reason code from the approval form.',
    ),
    ControlCheck(
        check_id="DGC-0060-09",
        collection='consents',
        path='status',
        operator='one_of',
        expected=('granted', 'withdrawn'),
        severity='medium',
        objective='banking supplier: keep consent lifecycle labels explicit',
        recommendation='banking supplier: Record a supported granted or withdrawn state.',
    ),
    ControlCheck(
        check_id="DGC-0060-10",
        collection='consents',
        path='captured_at',
        operator='iso8601',
        expected=None,
        severity='medium',
        objective='banking supplier: preserve consent capture timestamps',
        recommendation='banking supplier: Use the service timestamp for consent changes.',
    ),
    ControlCheck(
        check_id="DGC-0060-11",
        collection='impact_assessments',
        path='status',
        operator='one_of',
        expected=('draft', 'reviewed', 'approved'),
        severity='high',
        objective='banking supplier: retain a human review lifecycle for impact records',
        recommendation='banking supplier: Route the assessment through its review process.',
    ),
    ControlCheck(
        check_id="DGC-0060-12",
        collection='impact_assessments',
        path='dataset_id',
        operator='synthetic_id',
        expected=None,
        severity='high',
        objective='banking supplier: scope assessments to a same-organization dataset',
        recommendation='banking supplier: Select a dataset before recording an assessment.',
    ),
    ControlCheck(
        check_id="DGC-0060-13",
        collection='exceptions',
        path='status',
        operator='one_of',
        expected=('pending_approval', 'approved', 'denied'),
        severity='high',
        objective='banking supplier: keep exceptions within explicit approval states',
        recommendation='banking supplier: Obtain a reason-coded decision from an authorized reviewer.',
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
