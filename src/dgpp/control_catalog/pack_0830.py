"""Domain-specific operational controls for Manufacturing Claims / Consent, rights request, impact, and approval lifecycle."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0830"
PACK_NAME = 'Manufacturing Claims / Consent, rights request, impact, and approval lifecycle'
DOMAIN_CONTEXT = 'manufacturing claims'
CONTROL_FAMILY = 'privacy_lifecycle'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0830-01",
        collection='privacy_requests',
        path='request_type',
        operator='one_of',
        expected=('access', 'deletion'),
        severity='high',
        objective='manufacturing claims: use an explicit supported rights request type',
        recommendation='manufacturing claims: Classify the request before routing it.',
    ),
    ControlCheck(
        check_id="DGC-0830-02",
        collection='privacy_requests',
        path='status',
        operator='one_of',
        expected=('pending_approval', 'approved', 'denied'),
        severity='high',
        objective='manufacturing claims: keep request lifecycle state within approved transitions',
        recommendation='manufacturing claims: Use the service decision workflow.',
    ),
    ControlCheck(
        check_id="DGC-0830-03",
        collection='privacy_requests',
        path='received_at',
        operator='iso8601',
        expected=None,
        severity='medium',
        objective='manufacturing claims: preserve the request intake timestamp',
        recommendation='manufacturing claims: Use the service timestamp.',
    ),
    ControlCheck(
        check_id="DGC-0830-04",
        collection='privacy_requests',
        path='due_in_days',
        operator='integer_range',
        expected=(1, 365),
        severity='medium',
        objective='manufacturing claims: keep the operational due interval within its configured bound',
        recommendation='manufacturing claims: Choose a supported review interval.',
    ),
    ControlCheck(
        check_id="DGC-0830-05",
        collection='privacy_requests',
        path='approval_id',
        operator='synthetic_id',
        expected=None,
        severity='high',
        objective='manufacturing claims: link a request to its scoped approval record',
        recommendation='manufacturing claims: Create the linked approval with the request workflow.',
    ),
    ControlCheck(
        check_id="DGC-0830-06",
        collection='approvals',
        path='status',
        operator='one_of',
        expected=('pending', 'approved', 'denied'),
        severity='high',
        objective='manufacturing claims: keep linked reviewer decisions in a supported approval state',
        recommendation='manufacturing claims: Complete the approval workflow with an authorized reviewer.',
    ),
    ControlCheck(
        check_id="DGC-0830-07",
        collection='approvals',
        path='decision',
        operator='one_of',
        expected=(None, 'approve', 'deny'),
        severity='high',
        objective='manufacturing claims: retain a supported outcome or an open human decision',
        recommendation='manufacturing claims: Use the explicit approve or deny action.',
    ),
    ControlCheck(
        check_id="DGC-0830-08",
        collection='approvals',
        path='reason_code',
        operator='one_of',
        expected=(None, 'evidence_verified', 'scope_confirmed', 'not_in_scope', 'duplicate_request'),
        severity='medium',
        objective='manufacturing claims: use a supported reason when an approval is decided',
        recommendation='manufacturing claims: Select a reason code from the approval form.',
    ),
    ControlCheck(
        check_id="DGC-0830-09",
        collection='consents',
        path='status',
        operator='one_of',
        expected=('granted', 'withdrawn'),
        severity='medium',
        objective='manufacturing claims: keep consent lifecycle labels explicit',
        recommendation='manufacturing claims: Record a supported granted or withdrawn state.',
    ),
    ControlCheck(
        check_id="DGC-0830-10",
        collection='consents',
        path='captured_at',
        operator='iso8601',
        expected=None,
        severity='medium',
        objective='manufacturing claims: preserve consent capture timestamps',
        recommendation='manufacturing claims: Use the service timestamp for consent changes.',
    ),
    ControlCheck(
        check_id="DGC-0830-11",
        collection='impact_assessments',
        path='status',
        operator='one_of',
        expected=('draft', 'reviewed', 'approved'),
        severity='high',
        objective='manufacturing claims: retain a human review lifecycle for impact records',
        recommendation='manufacturing claims: Route the assessment through its review process.',
    ),
    ControlCheck(
        check_id="DGC-0830-12",
        collection='impact_assessments',
        path='dataset_id',
        operator='synthetic_id',
        expected=None,
        severity='high',
        objective='manufacturing claims: scope assessments to a same-organization dataset',
        recommendation='manufacturing claims: Select a dataset before recording an assessment.',
    ),
    ControlCheck(
        check_id="DGC-0830-13",
        collection='exceptions',
        path='status',
        operator='one_of',
        expected=('pending_approval', 'approved', 'denied'),
        severity='high',
        objective='manufacturing claims: keep exceptions within explicit approval states',
        recommendation='manufacturing claims: Obtain a reason-coded decision from an authorized reviewer.',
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
