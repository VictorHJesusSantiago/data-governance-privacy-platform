"""Domain-specific operational controls for Banking Billing / Consent, rights request, impact, and approval lifecycle."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0020"
PACK_NAME = 'Banking Billing / Consent, rights request, impact, and approval lifecycle'
DOMAIN_CONTEXT = 'banking billing'
CONTROL_FAMILY = 'privacy_lifecycle'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0020-01",
        collection='privacy_requests',
        path='request_type',
        operator='one_of',
        expected=('access', 'deletion'),
        severity='high',
        objective='banking billing: use an explicit supported rights request type',
        recommendation='banking billing: Classify the request before routing it.',
    ),
    ControlCheck(
        check_id="DGC-0020-02",
        collection='privacy_requests',
        path='status',
        operator='one_of',
        expected=('pending_approval', 'approved', 'denied'),
        severity='high',
        objective='banking billing: keep request lifecycle state within approved transitions',
        recommendation='banking billing: Use the service decision workflow.',
    ),
    ControlCheck(
        check_id="DGC-0020-03",
        collection='privacy_requests',
        path='received_at',
        operator='iso8601',
        expected=None,
        severity='medium',
        objective='banking billing: preserve the request intake timestamp',
        recommendation='banking billing: Use the service timestamp.',
    ),
    ControlCheck(
        check_id="DGC-0020-04",
        collection='privacy_requests',
        path='due_in_days',
        operator='integer_range',
        expected=(1, 365),
        severity='medium',
        objective='banking billing: keep the operational due interval within its configured bound',
        recommendation='banking billing: Choose a supported review interval.',
    ),
    ControlCheck(
        check_id="DGC-0020-05",
        collection='privacy_requests',
        path='approval_id',
        operator='synthetic_id',
        expected=None,
        severity='high',
        objective='banking billing: link a request to its scoped approval record',
        recommendation='banking billing: Create the linked approval with the request workflow.',
    ),
    ControlCheck(
        check_id="DGC-0020-06",
        collection='approvals',
        path='status',
        operator='one_of',
        expected=('pending', 'approved', 'denied'),
        severity='high',
        objective='banking billing: keep linked reviewer decisions in a supported approval state',
        recommendation='banking billing: Complete the approval workflow with an authorized reviewer.',
    ),
    ControlCheck(
        check_id="DGC-0020-07",
        collection='approvals',
        path='decision',
        operator='one_of',
        expected=(None, 'approve', 'deny'),
        severity='high',
        objective='banking billing: retain a supported outcome or an open human decision',
        recommendation='banking billing: Use the explicit approve or deny action.',
    ),
    ControlCheck(
        check_id="DGC-0020-08",
        collection='approvals',
        path='reason_code',
        operator='one_of',
        expected=(None, 'evidence_verified', 'scope_confirmed', 'not_in_scope', 'duplicate_request'),
        severity='medium',
        objective='banking billing: use a supported reason when an approval is decided',
        recommendation='banking billing: Select a reason code from the approval form.',
    ),
    ControlCheck(
        check_id="DGC-0020-09",
        collection='consents',
        path='status',
        operator='one_of',
        expected=('granted', 'withdrawn'),
        severity='medium',
        objective='banking billing: keep consent lifecycle labels explicit',
        recommendation='banking billing: Record a supported granted or withdrawn state.',
    ),
    ControlCheck(
        check_id="DGC-0020-10",
        collection='consents',
        path='captured_at',
        operator='iso8601',
        expected=None,
        severity='medium',
        objective='banking billing: preserve consent capture timestamps',
        recommendation='banking billing: Use the service timestamp for consent changes.',
    ),
    ControlCheck(
        check_id="DGC-0020-11",
        collection='impact_assessments',
        path='status',
        operator='one_of',
        expected=('draft', 'reviewed', 'approved'),
        severity='high',
        objective='banking billing: retain a human review lifecycle for impact records',
        recommendation='banking billing: Route the assessment through its review process.',
    ),
    ControlCheck(
        check_id="DGC-0020-12",
        collection='impact_assessments',
        path='dataset_id',
        operator='synthetic_id',
        expected=None,
        severity='high',
        objective='banking billing: scope assessments to a same-organization dataset',
        recommendation='banking billing: Select a dataset before recording an assessment.',
    ),
    ControlCheck(
        check_id="DGC-0020-13",
        collection='exceptions',
        path='status',
        operator='one_of',
        expected=('pending_approval', 'approved', 'denied'),
        severity='high',
        objective='banking billing: keep exceptions within explicit approval states',
        recommendation='banking billing: Obtain a reason-coded decision from an authorized reviewer.',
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
