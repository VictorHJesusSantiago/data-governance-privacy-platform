"""Domain-specific operational controls for Healthcare Billing / Consent, rights request, impact, and approval lifecycle."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0220"
PACK_NAME = 'Healthcare Billing / Consent, rights request, impact, and approval lifecycle'
DOMAIN_CONTEXT = 'healthcare billing'
CONTROL_FAMILY = 'privacy_lifecycle'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0220-01",
        collection='privacy_requests',
        path='request_type',
        operator='one_of',
        expected=('access', 'deletion'),
        severity='high',
        objective='healthcare billing: use an explicit supported rights request type',
        recommendation='healthcare billing: Classify the request before routing it.',
    ),
    ControlCheck(
        check_id="DGC-0220-02",
        collection='privacy_requests',
        path='status',
        operator='one_of',
        expected=('pending_approval', 'approved', 'denied'),
        severity='high',
        objective='healthcare billing: keep request lifecycle state within approved transitions',
        recommendation='healthcare billing: Use the service decision workflow.',
    ),
    ControlCheck(
        check_id="DGC-0220-03",
        collection='privacy_requests',
        path='received_at',
        operator='iso8601',
        expected=None,
        severity='medium',
        objective='healthcare billing: preserve the request intake timestamp',
        recommendation='healthcare billing: Use the service timestamp.',
    ),
    ControlCheck(
        check_id="DGC-0220-04",
        collection='privacy_requests',
        path='due_in_days',
        operator='integer_range',
        expected=(1, 365),
        severity='medium',
        objective='healthcare billing: keep the operational due interval within its configured bound',
        recommendation='healthcare billing: Choose a supported review interval.',
    ),
    ControlCheck(
        check_id="DGC-0220-05",
        collection='privacy_requests',
        path='approval_id',
        operator='synthetic_id',
        expected=None,
        severity='high',
        objective='healthcare billing: link a request to its scoped approval record',
        recommendation='healthcare billing: Create the linked approval with the request workflow.',
    ),
    ControlCheck(
        check_id="DGC-0220-06",
        collection='approvals',
        path='status',
        operator='one_of',
        expected=('pending', 'approved', 'denied'),
        severity='high',
        objective='healthcare billing: keep linked reviewer decisions in a supported approval state',
        recommendation='healthcare billing: Complete the approval workflow with an authorized reviewer.',
    ),
    ControlCheck(
        check_id="DGC-0220-07",
        collection='approvals',
        path='decision',
        operator='one_of',
        expected=(None, 'approve', 'deny'),
        severity='high',
        objective='healthcare billing: retain a supported outcome or an open human decision',
        recommendation='healthcare billing: Use the explicit approve or deny action.',
    ),
    ControlCheck(
        check_id="DGC-0220-08",
        collection='approvals',
        path='reason_code',
        operator='one_of',
        expected=(None, 'evidence_verified', 'scope_confirmed', 'not_in_scope', 'duplicate_request'),
        severity='medium',
        objective='healthcare billing: use a supported reason when an approval is decided',
        recommendation='healthcare billing: Select a reason code from the approval form.',
    ),
    ControlCheck(
        check_id="DGC-0220-09",
        collection='consents',
        path='status',
        operator='one_of',
        expected=('granted', 'withdrawn'),
        severity='medium',
        objective='healthcare billing: keep consent lifecycle labels explicit',
        recommendation='healthcare billing: Record a supported granted or withdrawn state.',
    ),
    ControlCheck(
        check_id="DGC-0220-10",
        collection='consents',
        path='captured_at',
        operator='iso8601',
        expected=None,
        severity='medium',
        objective='healthcare billing: preserve consent capture timestamps',
        recommendation='healthcare billing: Use the service timestamp for consent changes.',
    ),
    ControlCheck(
        check_id="DGC-0220-11",
        collection='impact_assessments',
        path='status',
        operator='one_of',
        expected=('draft', 'reviewed', 'approved'),
        severity='high',
        objective='healthcare billing: retain a human review lifecycle for impact records',
        recommendation='healthcare billing: Route the assessment through its review process.',
    ),
    ControlCheck(
        check_id="DGC-0220-12",
        collection='impact_assessments',
        path='dataset_id',
        operator='synthetic_id',
        expected=None,
        severity='high',
        objective='healthcare billing: scope assessments to a same-organization dataset',
        recommendation='healthcare billing: Select a dataset before recording an assessment.',
    ),
    ControlCheck(
        check_id="DGC-0220-13",
        collection='exceptions',
        path='status',
        operator='one_of',
        expected=('pending_approval', 'approved', 'denied'),
        severity='high',
        objective='healthcare billing: keep exceptions within explicit approval states',
        recommendation='healthcare billing: Obtain a reason-coded decision from an authorized reviewer.',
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
