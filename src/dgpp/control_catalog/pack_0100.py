"""Domain-specific operational controls for Banking Reporting / Consent, rights request, impact, and approval lifecycle."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0100"
PACK_NAME = 'Banking Reporting / Consent, rights request, impact, and approval lifecycle'
DOMAIN_CONTEXT = 'banking reporting'
CONTROL_FAMILY = 'privacy_lifecycle'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0100-01",
        collection='privacy_requests',
        path='request_type',
        operator='one_of',
        expected=('access', 'deletion'),
        severity='high',
        objective='banking reporting: use an explicit supported rights request type',
        recommendation='banking reporting: Classify the request before routing it.',
    ),
    ControlCheck(
        check_id="DGC-0100-02",
        collection='privacy_requests',
        path='status',
        operator='one_of',
        expected=('pending_approval', 'approved', 'denied'),
        severity='high',
        objective='banking reporting: keep request lifecycle state within approved transitions',
        recommendation='banking reporting: Use the service decision workflow.',
    ),
    ControlCheck(
        check_id="DGC-0100-03",
        collection='privacy_requests',
        path='received_at',
        operator='iso8601',
        expected=None,
        severity='medium',
        objective='banking reporting: preserve the request intake timestamp',
        recommendation='banking reporting: Use the service timestamp.',
    ),
    ControlCheck(
        check_id="DGC-0100-04",
        collection='privacy_requests',
        path='due_in_days',
        operator='integer_range',
        expected=(1, 365),
        severity='medium',
        objective='banking reporting: keep the operational due interval within its configured bound',
        recommendation='banking reporting: Choose a supported review interval.',
    ),
    ControlCheck(
        check_id="DGC-0100-05",
        collection='privacy_requests',
        path='approval_id',
        operator='synthetic_id',
        expected=None,
        severity='high',
        objective='banking reporting: link a request to its scoped approval record',
        recommendation='banking reporting: Create the linked approval with the request workflow.',
    ),
    ControlCheck(
        check_id="DGC-0100-06",
        collection='approvals',
        path='status',
        operator='one_of',
        expected=('pending', 'approved', 'denied'),
        severity='high',
        objective='banking reporting: keep linked reviewer decisions in a supported approval state',
        recommendation='banking reporting: Complete the approval workflow with an authorized reviewer.',
    ),
    ControlCheck(
        check_id="DGC-0100-07",
        collection='approvals',
        path='decision',
        operator='one_of',
        expected=(None, 'approve', 'deny'),
        severity='high',
        objective='banking reporting: retain a supported outcome or an open human decision',
        recommendation='banking reporting: Use the explicit approve or deny action.',
    ),
    ControlCheck(
        check_id="DGC-0100-08",
        collection='approvals',
        path='reason_code',
        operator='one_of',
        expected=(None, 'evidence_verified', 'scope_confirmed', 'not_in_scope', 'duplicate_request'),
        severity='medium',
        objective='banking reporting: use a supported reason when an approval is decided',
        recommendation='banking reporting: Select a reason code from the approval form.',
    ),
    ControlCheck(
        check_id="DGC-0100-09",
        collection='consents',
        path='status',
        operator='one_of',
        expected=('granted', 'withdrawn'),
        severity='medium',
        objective='banking reporting: keep consent lifecycle labels explicit',
        recommendation='banking reporting: Record a supported granted or withdrawn state.',
    ),
    ControlCheck(
        check_id="DGC-0100-10",
        collection='consents',
        path='captured_at',
        operator='iso8601',
        expected=None,
        severity='medium',
        objective='banking reporting: preserve consent capture timestamps',
        recommendation='banking reporting: Use the service timestamp for consent changes.',
    ),
    ControlCheck(
        check_id="DGC-0100-11",
        collection='impact_assessments',
        path='status',
        operator='one_of',
        expected=('draft', 'reviewed', 'approved'),
        severity='high',
        objective='banking reporting: retain a human review lifecycle for impact records',
        recommendation='banking reporting: Route the assessment through its review process.',
    ),
    ControlCheck(
        check_id="DGC-0100-12",
        collection='impact_assessments',
        path='dataset_id',
        operator='synthetic_id',
        expected=None,
        severity='high',
        objective='banking reporting: scope assessments to a same-organization dataset',
        recommendation='banking reporting: Select a dataset before recording an assessment.',
    ),
    ControlCheck(
        check_id="DGC-0100-13",
        collection='exceptions',
        path='status',
        operator='one_of',
        expected=('pending_approval', 'approved', 'denied'),
        severity='high',
        objective='banking reporting: keep exceptions within explicit approval states',
        recommendation='banking reporting: Obtain a reason-coded decision from an authorized reviewer.',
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
