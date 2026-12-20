"""Domain-specific operational controls for Education Supplier / Consent, rights request, impact, and approval lifecycle."""

from .runtime import ControlCheck, evaluate_pack

PACK_ID = "DGC-0560"
PACK_NAME = 'Education Supplier / Consent, rights request, impact, and approval lifecycle'
DOMAIN_CONTEXT = 'education supplier'
CONTROL_FAMILY = 'privacy_lifecycle'
PACK_VERSION = 1
CONTROLS = (
    ControlCheck(
        check_id="DGC-0560-01",
        collection='privacy_requests',
        path='request_type',
        operator='one_of',
        expected=('access', 'deletion'),
        severity='high',
        objective='education supplier: use an explicit supported rights request type',
        recommendation='education supplier: Classify the request before routing it.',
    ),
    ControlCheck(
        check_id="DGC-0560-02",
        collection='privacy_requests',
        path='status',
        operator='one_of',
        expected=('pending_approval', 'approved', 'denied'),
        severity='high',
        objective='education supplier: keep request lifecycle state within approved transitions',
        recommendation='education supplier: Use the service decision workflow.',
    ),
    ControlCheck(
        check_id="DGC-0560-03",
        collection='privacy_requests',
        path='received_at',
        operator='iso8601',
        expected=None,
        severity='medium',
        objective='education supplier: preserve the request intake timestamp',
        recommendation='education supplier: Use the service timestamp.',
    ),
    ControlCheck(
        check_id="DGC-0560-04",
        collection='privacy_requests',
        path='due_in_days',
        operator='integer_range',
        expected=(1, 365),
        severity='medium',
        objective='education supplier: keep the operational due interval within its configured bound',
        recommendation='education supplier: Choose a supported review interval.',
    ),
    ControlCheck(
        check_id="DGC-0560-05",
        collection='privacy_requests',
        path='approval_id',
        operator='synthetic_id',
        expected=None,
        severity='high',
        objective='education supplier: link a request to its scoped approval record',
        recommendation='education supplier: Create the linked approval with the request workflow.',
    ),
    ControlCheck(
        check_id="DGC-0560-06",
        collection='approvals',
        path='status',
        operator='one_of',
        expected=('pending', 'approved', 'denied'),
        severity='high',
        objective='education supplier: keep linked reviewer decisions in a supported approval state',
        recommendation='education supplier: Complete the approval workflow with an authorized reviewer.',
    ),
    ControlCheck(
        check_id="DGC-0560-07",
        collection='approvals',
        path='decision',
        operator='one_of',
        expected=(None, 'approve', 'deny'),
        severity='high',
        objective='education supplier: retain a supported outcome or an open human decision',
        recommendation='education supplier: Use the explicit approve or deny action.',
    ),
    ControlCheck(
        check_id="DGC-0560-08",
        collection='approvals',
        path='reason_code',
        operator='one_of',
        expected=(None, 'evidence_verified', 'scope_confirmed', 'not_in_scope', 'duplicate_request'),
        severity='medium',
        objective='education supplier: use a supported reason when an approval is decided',
        recommendation='education supplier: Select a reason code from the approval form.',
    ),
    ControlCheck(
        check_id="DGC-0560-09",
        collection='consents',
        path='status',
        operator='one_of',
        expected=('granted', 'withdrawn'),
        severity='medium',
        objective='education supplier: keep consent lifecycle labels explicit',
        recommendation='education supplier: Record a supported granted or withdrawn state.',
    ),
    ControlCheck(
        check_id="DGC-0560-10",
        collection='consents',
        path='captured_at',
        operator='iso8601',
        expected=None,
        severity='medium',
        objective='education supplier: preserve consent capture timestamps',
        recommendation='education supplier: Use the service timestamp for consent changes.',
    ),
    ControlCheck(
        check_id="DGC-0560-11",
        collection='impact_assessments',
        path='status',
        operator='one_of',
        expected=('draft', 'reviewed', 'approved'),
        severity='high',
        objective='education supplier: retain a human review lifecycle for impact records',
        recommendation='education supplier: Route the assessment through its review process.',
    ),
    ControlCheck(
        check_id="DGC-0560-12",
        collection='impact_assessments',
        path='dataset_id',
        operator='synthetic_id',
        expected=None,
        severity='high',
        objective='education supplier: scope assessments to a same-organization dataset',
        recommendation='education supplier: Select a dataset before recording an assessment.',
    ),
    ControlCheck(
        check_id="DGC-0560-13",
        collection='exceptions',
        path='status',
        operator='one_of',
        expected=('pending_approval', 'approved', 'denied'),
        severity='high',
        objective='education supplier: keep exceptions within explicit approval states',
        recommendation='education supplier: Obtain a reason-coded decision from an authorized reviewer.',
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
